"""Independent, content-anchored recovery for photographed legacy answer forms.

No photo names, learned exam answers or pre-recorded image coordinates are used.
The affine normalization only chooses a view; it does not invent grid rows.
The existing lattice detector must then confirm all row endpoints/outlines.
"""
import itertools
import cv2 as cv
import numpy as np
from . import omr
from .legacy_lattice import main_positions,reserve_positions


def balanced_geometry(rgb):
    """Use local luminance compensation only for locating printed geometry."""
    g=omr.geometry_gray(rgb)
    paper=cv.GaussianBlur(cv.morphologyEx(g,cv.MORPH_CLOSE,np.ones((51,51),np.uint8)),(31,31),0)
    # Retain low-contrast print on a shadowed or yellow background.
    return np.clip(g.astype(np.float32)*240/np.maximum(paper.astype(np.float32),55),0,255).astype(np.uint8)


def header_group(rgb):
    """Four equivalent headers, independent of their absolute page height."""
    g=omr.geometry_gray(rgb); h,w=g.shape
    local=balanced_geometry(rgb)
    candidates=[]
    for source in (g,local):
        for threshold in (95,130,165,190):
            mask=(source<threshold).astype(np.uint8)*255
            mask=cv.morphologyEx(mask,cv.MORPH_CLOSE,np.ones((3,17),np.uint8))
            mask=cv.morphologyEx(mask,cv.MORPH_OPEN,np.ones((5,45),np.uint8))
            contours,_=cv.findContours(mask,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
            bars=[]
            for ct in contours:
                (x,y),(a,b),_=cv.minAreaRect(ct); wide,narrow=max(a,b),min(a,b)
                if not (.075*w<wide<.29*w and 6<narrow<75 and 5<wide/narrow<17): continue
                if cv.contourArea(ct)<.68*wide*narrow: continue
                # A grey alternating row in a dark photo can be a large
                # rectangle too. Require strong *local* print contrast over
                # the central bar, not size or absolute darkness alone.
                box=cv.boxPoints(cv.minAreaRect(ct))
                inner=np.round(np.array([x,y])+(box-np.array([x,y]))*.72).astype(np.int32)
                bx,by,bw,bh=cv.boundingRect(inner)
                if bx<0 or by<0 or bx+bw>w or by+bh>h: continue
                inside=np.zeros((bh,bw),np.uint8); cv.fillConvexPoly(inside,(inner-[bx,by]).astype(np.int32),1)
                pixels=local[by:by+bh,bx:bx+bw][inside>0]
                if not len(pixels) or np.median(pixels)>155 or np.mean(pixels<175)<.70: continue
                v=box[1]-box[0]; u=box[2]-box[1]
                vec=v if np.linalg.norm(v)>np.linalg.norm(u) else u
                if abs(vec[0])<abs(vec[1])*3: continue
                bars.append((x,y,wide,narrow))
            # Bound combinations even for a picture of a busy document.
            bars=sorted(bars,key=lambda p:p[2]*p[3],reverse=True)[:18]
            for group in itertools.combinations(sorted(bars),4):
                q=np.array(group); delta=np.diff(q[:,:2],axis=0); pitch=np.linalg.norm(delta,axis=1)
                width=q[:,2]; ratio=pitch/((width[:-1]+width[1:])/2)
                if min(pitch)<.10*w or max(pitch)>1.30*min(pitch) or min(ratio)<.89 or max(ratio)>1.55: continue
                if max(width)>1.38*min(width) or max(q[:,3])>1.8*min(q[:,3]): continue
                if q[-1,0]-q[0,0]<.38*w: continue
                slope=(q[-1,1]-q[0,1])/(q[-1,0]-q[0,0])
                if abs(slope)>.27: continue
                residual=abs(q[:,1]-(q[0,1]+slope*(q[:,0]-q[0,0])))
                if max(residual)>max(18,.12*np.median(pitch)): continue
                score=float(np.mean(width*q[:,3]))/(1+np.std(pitch)/np.mean(pitch)*4+np.mean(residual)/20)
                candidates.append((score,q))
    return max(candidates,key=lambda v:v[0])[1] if candidates else None


def normalize_headers(rgb,bars):
    """Place the actual header line at a common scale and angle."""
    v=bars[-1,:2]-bars[0,:2]; pitch=np.linalg.norm(v)/3
    scale=250/pitch
    if not .65<=scale<=2.4: raise ValueError('Escala de cabeceras no verificable.')
    unit=v/np.linalg.norm(v)
    matrix=scale*np.array([[unit[0],unit[1]],[-unit[1],unit[0]]])
    offset=np.array([omr.WIDTH/2,285])-matrix@bars[:,:2].mean(0)
    return cv.warpAffine(rgb,np.column_stack([matrix,offset]),(omr.WIDTH,omr.HEIGHT),borderValue=(255,255,255))


def reserve_strip(rgb):
    """Find a short band of printed circles, not a hard-coded top margin.

    Refuse dense pages and incomplete strips. The final 3x3 lattice check is
    independent of this coarse Hough seed.
    """
    g=balanced_geometry(rgb); h,w=g.shape
    circles=cv.HoughCircles(cv.GaussianBlur(g,(3,3),0),cv.HOUGH_GRADIENT,1,13,param1=55,param2=17,minRadius=4,maxRadius=23)
    if circles is None: return None
    points=circles[0]
    if not 19<=len(points)<=72: return None
    # Seek a band holding most of the real circle centers; tolerate isolated
    # false detections from the page title and handwritten notes.
    ys=points[:,1]
    near=np.abs(ys[:,None]-ys)<=h*.075
    seed=ys[int(near.sum(1).argmax())]
    p=points[abs(ys-seed)<=h*.075]
    if len(p)<19 or len(p)<.65*len(points): return None
    radius=float(np.median(p[:,2])); p=p[abs(p[:,2]-radius)<=max(3,radius*.45)]
    if len(p)<19: return None
    lo,hi=np.percentile(p[:,0],[3,97]); span=hi-lo
    if span<.29*w or np.ptp(p[:,1])>h*.17: return None
    scale=760/span
    if not .62<=scale<=2.4: return None
    # The reserve page must be upright; a full upside-down page has its
    # printed reserve band at the bottom, and is tried separately at 180°.
    if np.median(p[:,1])>h*.57: return None
    mat=np.float32([[scale,0,w/2-scale*(lo+hi)/2],[0,scale,175-scale*np.median(p[:,1])]])
    return cv.warpAffine(rgb,mat,(w,h),borderValue=(255,255,255))


def recover_main(view,bars):
    candidate=normalize_headers(view,bars)
    geometry=np.repeat(balanced_geometry(candidate)[...,None],3,axis=2)
    positions=main_positions(geometry)
    return candidate,omr.scan_legacy_photo(candidate,positions,strict_color=True)


def recover(raw,aligned):
    """Try a finite set of geometry-only normalizations, sampling real ink."""
    # Do not deduplicate by an exam hash or retain state between calls.
    for view in (raw,aligned):
        bars=header_group(view)
        if bars is not None and np.median(bars[:,1])<omr.HEIGHT*.62:
            try:
                return recover_main(view,bars)
            except (ValueError,cv.error,IndexError): pass
    for view in (raw,aligned):
        try:
            candidate=reserve_strip(view)
            if candidate is None: continue
            geometry=np.repeat(balanced_geometry(candidate)[...,None],3,axis=2)
            positions=reserve_positions(geometry)
            return candidate,omr.scan_legacy_photo(candidate,positions,strict_color=True)
        except (ValueError,cv.error,IndexError): pass
    raise ValueError('No se confirma una geometría alternativa completa.')
