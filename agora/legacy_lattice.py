"""Geometry recovery for the legacy 120+9 three-option printed family.

Only complete, independently supported column sequences are returned. The
original RGB pixels are always used for interpreting ink, not the geometry mask.
"""
import itertools
import cv2 as cv
import numpy as np
from . import omr


def headers(gray):
    h,w=gray.shape
    # Relative contrast helps uneven exposure; absolute masks retain solid bars.
    local=cv.morphologyEx(gray,cv.MORPH_CLOSE,np.ones((75,15),np.uint8))
    masks=[(gray<t) for t in (85,105,125,145,165)]
    masks.append(local.astype(np.int16)-gray>55)
    for mask in masks:
        m=cv.morphologyEx(mask.astype(np.uint8)*255,cv.MORPH_CLOSE,np.ones((3,15),np.uint8))
        m=cv.morphologyEx(m,cv.MORPH_OPEN,np.ones((8,58),np.uint8))
        contours,_=cv.findContours(m,cv.RETR_EXTERNAL,cv.CHAIN_APPROX_SIMPLE)
        bars=[]
        for c in contours:
            (x,y),(a,b),_=cv.minAreaRect(c); width,height=max(a,b),min(a,b)
            if .11*w<width<.27*w and 10<height<65 and 5<width/height<13 and .09*h<y<.40*h:
                if cv.contourArea(c)>.65*width*height: bars.append((x,y,width,height))
        for group in itertools.combinations(sorted(bars),4):
            q=np.asarray(group); dx=np.diff(q[:,0]); width=q[:,2]
            if np.ptp(q[:,1])>70 or min(dx)<.75*np.median(width) or max(dx)>1.35*np.median(width): continue
            if max(width)>1.35*min(width) or max(q[:,3])>1.6*min(q[:,3]): continue
            if q[-1,0]-q[0,0]<.50*w: continue
            return q
    return None


def main_positions(canvas):
    g=omr.geometry_gray(canvas); bars=headers(g)
    if bars is None: raise ValueError('No se confirman las cuatro cabeceras impresas.')
    ring,square=omr._shape_response(np.repeat(g[...,None],3,axis=2))
    positions=[]; ends=[]
    for col,(hx,hy,hw,hh) in enumerate(bars):
        # The three options belong to the right-hand half of each header.
        center=hx+.12*hw; gap0=hw*.139; pitch0=gap0*1.17
        y0=int(hy+hh*.5); lo=max(0,y0+3); hi=min(omr.HEIGHT-18,int(y0+pitch0*40))
        xs=np.arange(max(65,round(center-hw*.45)),min(omr.WIDTH-65,round(center+hw*.45)))
        if not len(xs) or hi-lo<25*pitch0: raise ValueError('Columna recortada.')
        ys=np.arange(lo,hi); best=np.full((len(ys),len(xs)),-100.,np.float32); gaps=np.zeros(best.shape,np.int16)
        for gap in range(max(16,round(gap0*.75)),min(56,round(gap0*1.35)+1)):
            a=ring[lo:hi,xs-gap]; b=ring[lo:hi,xs]; c=ring[lo:hi,xs+gap]
            score=(a+b+c)/3-.26*(np.maximum(np.maximum(a,b),c)-np.minimum(np.minimum(a,b),c))-.07*abs(gap-gap0)
            use=score>best; best[use]=score[use]; gaps[use]=gap
        ix=best.argmax(1); profile=best.max(1)
        peaks=np.flatnonzero((profile>=cv.dilate(profile[:,None],np.ones((max(9,round(pitch0*.6)),1),np.uint8)).ravel())&(profile>6))
        if len(peaks)<25: raise ValueError('No se reconocen suficientes filas bajo la cabecera.')
        py=ys[peaks]; strength=profile[peaks]; rr=np.arange(30)
        # 30 rows, including missing circles. Anchor the first row to the bar
        # and both ends to real evidence. Search modest perspective curvature.
        starts=np.arange(y0+max(4,pitch0*.19),y0+pitch0*.92,1.5)
        step=np.arange(max(18,pitch0*.80),pitch0*1.48,.55)
        bends=np.arange(-.30,.301,.025)
        a,b,c=np.meshgrid(starts,step,bends,indexing='ij')
        a,b,c=a.ravel(),b.ravel(),c.ravel()
        pred=a[:,None]+b[:,None]*rr+c[:,None]*rr*(rr-29)
        j=np.searchsorted(py,pred); l=np.clip(j-1,0,len(py)-1); r=np.clip(j,0,len(py)-1)
        ids=np.where(abs(py[l]-pred)<abs(py[r]-pred),l,r); delta=abs(py[ids]-pred)
        good=delta<b[:,None]*.24
        val=np.where(good,np.minimum(strength[ids],45)-1.4*delta,-12).sum(1)-20*abs((a-y0)/b-.47)
        val[(good.sum(1)<26)|~good[:,0]|~good[:,-1]]=-1e9
        if ends:
            prev_start,prev_end=ends[-1]
            val[(abs(a-prev_start)>max(45,pitch0*1.4))|(abs(pred[:,-1]-prev_end)>max(55,pitch0*1.6))]=-1e9
        k=int(val.argmax())
        if val[k]<180: raise ValueError(f'Secuencia de 30 filas no verificada. columna {col+1}, {good[k].sum()} filas, inicio {y0}, paso {pitch0:.1f}, candidatos {len(peaks)}')
        sel=peaks[ids[k]]; ok=good[k]
        xx=xs[ix[sel]].astype(float); yy=ys[sel].astype(float); gg=gaps[sel,ix[sel]].astype(float)
        for arr,lim in [(xx,14),(yy,10),(gg,7)]:
            trend=np.polyval(np.polyfit(rr[ok],arr[ok],2),rr)
            supported=ok&(abs(arr-trend)<lim)
            if supported.sum()<21: raise ValueError('Filas desalineadas.')
            trend=np.polyval(np.polyfit(rr[supported],arr[supported],2),rr)
            arr[~supported]=trend[~supported]
        ends.append((yy[0],yy[-1]))
        pts=refine(ring,[(x+d*j,y) for x,y,d in zip(xx,yy,gg) for j in (-1,0,1)]).reshape(30,3,2)
        x,y=pts[:,:,0],pts[:,:,1]
        scores=ring[y,x]; shapes=scores-square[y,x]
        if (scores>7).sum()<69 or ((scores>7).sum(1)>=2).sum()<26 or np.median(shapes)<.25: raise ValueError('No se confirman las casillas circulares.')
        if np.any(np.diff(x,axis=1)<gap0*.62) or np.any(np.diff(x,axis=1)>gap0*1.55) or np.any(np.diff(y,axis=0)<pitch0*.48) or np.any(np.diff(y,axis=0)>pitch0*1.65): raise ValueError('Secuencia irregular.')
        positions.extend((str(col*30+i+1),[tuple(map(int,p)) for p in row]) for i,row in enumerate(pts))
    return positions


def refine(ring,points):
    out=[]
    for x,y in np.round(points).astype(int):
        rad=5
        if not rad<=x<ring.shape[1]-rad or not rad<=y<ring.shape[0]-rad: raise ValueError('Casilla fuera de la imagen.')
        gy,gx=np.mgrid[-rad:rad+1,-rad:rad+1]
        i,j=np.unravel_index(np.argmax(ring[y-rad:y+rad+1,x-rad:x+rad+1]-.8*np.hypot(gx,gy)),gy.shape)
        out.append((x+j-rad,y+i-rad))
    return np.array(out)


def reserve_candidates(canvas):
    gray=omr.geometry_gray(canvas); h,w=gray.shape
    # Reject a dense lower-page lattice before considering shallow reserves.
    circles=cv.HoughCircles(cv.GaussianBlur(gray,(3,3),0),cv.HOUGH_GRADIENT,1,16,param1=55,param2=15,minRadius=5,maxRadius=19)
    if circles is not None and (circles[0,:,1]>h*.43).sum()>65:
        raise ValueError('La hoja contiene una cuadrícula extensa.')
    ring,square=omr._shape_response(np.repeat(gray[...,None],3,axis=2))
    limit=int(h*.40); lo=50; hi=w-50
    best=np.full((limit-12,hi-lo),-100.,np.float32); gaps=np.zeros(best.shape,np.int16); slopes=np.zeros(best.shape,np.int8)
    x=np.arange(lo,hi); y=np.arange(6,limit-6)
    for gap in range(18,49,1):
        for tilt in (-3,0,3):
            a=ring[y[:,None]-tilt,x-gap]; b=ring[y[:,None],x]; c=ring[y[:,None]+tilt,x+gap]
            score=(a+b+c)/3-.40*(np.maximum(np.maximum(a,b),c)-np.minimum(np.minimum(a,b),c))
            # Require all three outlines; a dark heading or single mark is not a triplet.
            score[np.minimum(np.minimum(a,b),c)<5]=-100
            use=score>best; best[use]=score[use]; gaps[use]=gap; slopes[use]=tilt
    peak=(best>=cv.dilate(best,np.ones((13,19),np.uint8)))&(best>8)
    py,px=np.nonzero(peak); order=np.argsort(best[py,px])[::-1][:180]
    selected=[]
    for i in order:
        yy,xx=int(py[i]),int(px[i]); gap=int(gaps[yy,xx]); tilt=int(slopes[yy,xx]); cx=x[xx]; cy=y[yy]
        pts=np.array([(cx-gap,cy-tilt),(cx,cy),(cx+gap,cy+tilt)])
        if any(np.linalg.norm(pts[1]-p[1])<gap*.53 for _,p,_ in selected): continue
        sx,sy=pts.T
        if np.median((ring-square)[sy,sx])<.15: continue
        selected.append((float(best[yy,xx]),pts,gap))
    return selected,ring,square


def reserve_positions(canvas):
    rows,ring,square=reserve_candidates(canvas)
    # Reserve columns have exactly three triplets and no repeated lattice below.
    top=[r for r in rows if r[1][1,1]<omr.HEIGHT*.40]
    if len(top)<8: raise ValueError('No se confirma una hoja corta de reservas.')
    groups=[]
    for _,center,gap in top:
        nearby=sorted((r for r in top if abs(r[1][1,0]-center[1,0])<gap*.65),key=lambda r:r[1][1,1])
        for triple in itertools.combinations(nearby,3):
            y=np.array([p[1,1] for _,p,_ in triple]); d=np.diff(y); g=np.median([v for _,_,v in triple])
            if min(d)<g*.65 or max(d)>g*1.65 or abs(d[0]-d[1])>g*.25 or max(v for _,_,v in triple)>1.25*min(v for _,_,v in triple): continue
            pts=np.array([p for _,p,_ in triple])
            groups.append((sum(s for s,_,_ in triple),pts,g))
    # Remove duplicate triples across seeds.
    best=[]
    for score,pts,g in sorted(groups,key=lambda r:r[0],reverse=True):
        if any(np.linalg.norm(pts[:,1].mean(0)-q[:,1].mean(0))<g for _,q,_ in best): continue
        best.append((score,pts,g))
    fits=[]
    for combo in itertools.combinations(best[:48],3):
        q=sorted(combo,key=lambda r:r[1][:,1,0].mean()); xx=np.array([p[:,1,0].mean() for _,p,_ in q]); yy=np.array([p[:,1,1].mean() for _,p,_ in q]); gaps=np.array([g for _,_,g in q]); d=np.diff(xx); g=np.median(gaps)
        if min(d)<7.5*g or max(d)>12.5*g or max(d)>1.28*min(d) or np.ptp(yy)>max(40,2*g) or max(gaps)>1.35*min(gaps): continue
        if xx[-1]-xx[0]<omr.WIDTH*.34: continue
        fits.append((sum(s for s,_,_ in q),q))
    if not fits: raise ValueError('No se reconocen tres bloques de tres reservas.')
    fits.sort(key=lambda t:t[0],reverse=True)
    _,q=fits[0]; out=[]
    for col,(_,points,_) in enumerate(q):
        pts=refine(ring,points.reshape(-1,2)).reshape(3,3,2)
        for i,row in enumerate(pts):
            out.append((f'R{col*3+i+1}',[tuple(map(int,p)) for p in row]))
    return out


