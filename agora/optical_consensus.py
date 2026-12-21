"""Independent circular OMR detector: Hough centres and robust lattice fitting.

Unlike the older pixel-ring response, this path estimates actual circle centres,
fits row/column geometry and demands distributed evidence before numbering.
No stored answers, photo identifiers or previously scanned coordinates enter it.
"""
import itertools
import cv2 as cv
import numpy as np
from . import omr
from .legacy_recovery import balanced_geometry, header_group, normalize_headers
from .legacy_lattice import headers


def circles(view, radius=(5,19), threshold=18):
    g=balanced_geometry(view)
    g=cv.GaussianBlur(g,(5,5),0)
    out=cv.HoughCircles(g,cv.HOUGH_GRADIENT,1, max(9,radius[0]*2),
                        param1=72,param2=threshold,minRadius=int(radius[0]),maxRadius=int(radius[1]))
    if out is None: return np.empty((0,3),float)
    return np.asarray(out[0],float)


def _trend(x,y,degree=2):
    if len(x)<max(5,degree+2): raise ValueError('Faltan anclajes independientes.')
    keep=np.ones(len(x),bool)
    for _ in range(3):
        model=np.polyfit(x[keep],y[keep],degree)
        residual=abs(y-np.polyval(model,x))
        new=residual<=max(2.5,2.8*np.median(residual[keep]))
        if new.sum()<max(5,degree+2) or np.array_equal(new,keep): break
        keep=new
    return np.polyfit(x[keep],y[keep],degree)


def _triplet(points,gap,center=None):
    """Find three separate circular centres; do not score filled pixels."""
    if len(points)<3: return None
    best=None
    for b in points:
        if center is not None and abs(b[0]-center)>.55*gap: continue
        dl=b[0]-points[:,0]; dr=-dl
        left=points[(dl>.70*gap)&(dl<1.32*gap)&(abs(points[:,1]-b[1])<.37*gap)]
        right=points[(dr>.70*gap)&(dr<1.32*gap)&(abs(points[:,1]-b[1])<.37*gap)]
        for a,c in itertools.product(left,right):
            d1,d2=b[0]-a[0],c[0]-b[0]
            cost=abs(d1-d2)+abs((d1+d2)/2-gap)*.7+abs(a[1]-2*b[1]+c[1])*1.5
            if center is not None: cost+=abs(b[0]-center)*.20
            if cost>.55*gap: continue
            if best is None or cost<best[0]: best=cost,np.array([a,b,c])
    return best[1] if best else None


def _fit_rows(points,y0,pitch):
    if len(points)<55: raise ValueError('Pocas circunferencias independientes.')
    # Vote for a complete sequence of 30 rows using all detected circles and
    # a smooth change of row pitch under perspective. The headers anchor the
    # first row; the last row must also have real circle evidence.
    bins=np.arange(omr.HEIGHT,dtype=float)
    votes=np.zeros(omr.HEIGHT,np.float32)
    for _,y,_ in points:
        k=int(round(y))
        if 0<=k<len(votes): votes[k]+=1
    votes=cv.GaussianBlur(votes[:,None],(1, max(5,int(pitch*.35)|1)),max(.9,pitch*.105)).ravel()
    top=np.percentile(votes[votes>0],95) if np.any(votes>0) else 0
    if top<=0: raise ValueError('No hay votos para filas.')
    # Limit weight of a spurious dark region or a group of closely spaced labels.
    votes=np.minimum(votes/top,1.3)
    starts=np.arange(y0+pitch*.12,y0+pitch*.98,1.5)
    steps=np.arange(max(13,pitch*.77),pitch*1.46,.65)
    bends=np.arange(-.16,.161,.025)
    a,b,c=np.meshgrid(starts,steps,bends,indexing='ij')
    a,b,c=a.ravel(),b.ravel(),c.ravel()
    rr=np.arange(30)
    predicted=a[:,None]+b[:,None]*rr+c[:,None]*rr*(rr-29)
    idx=np.round(predicted).astype(int)
    valid=(idx[:,0]>=0)&(idx[:,-1]<len(votes)-3)
    idx=np.clip(idx,0,len(votes)-1)
    v=votes[idx]
    support=v>.28
    ranking=v.sum(1)-1.4*abs((a-y0)/b-.47)
    ranking[(support.sum(1)<25)|~support[:,0]|~support[:,-1]|~valid]=-1e9
    k=int(ranking.argmax())
    if ranking[k]<13: raise ValueError('La secuencia de 30 filas no se ha confirmado por círculos.')
    return predicted[k],float(b[k])


def main_positions(view,points=None,bars=None):
    if bars is None:
        bars=headers(omr.geometry_gray(view))
        if bars is None: bars=header_group(view)
    if bars is None: raise ValueError('No se han localizado las cuatro cabeceras.')
    if np.median(bars[:,1])>omr.HEIGHT*.55: raise ValueError('Cabeceras invertidas.')
    width=float(np.median(bars[:,2])); r=(max(4,round(width*.025)),min(25,max(7,round(width*.075))))
    if points is None: points=circles(view,r)
    if len(points)<220: raise ValueError('No se detecta una cuadrícula extensa de círculos.')
    output=[]; ends=[]
    for col,(hx,hy,hw,hh) in enumerate(bars):
        initial_gap=hw*.139; center=hx+hw*.12; pitch=hw*.16; y0=hy+hh/2
        # Angle and taper are inferred separately for each column.
        p=points[(abs(points[:,0]-center)<hw*.48)&(points[:,1]>y0)&(points[:,1]<min(omr.HEIGHT,y0+pitch*44))]
        if len(p)<60: raise ValueError('Columna insuficiente.')
        ys,step=_fit_rows(p,y0,pitch)
        samples=[]; neighborhoods=[]
        for i,y in enumerate(ys):
            nearby=p[abs(p[:,1]-y)<step*.26]
            neighborhoods.append(nearby)
            t=_triplet(nearby,initial_gap,center)
            if t is not None:
                samples.append((i,t[1,0],(t[-1,0]-t[0,0])/2,t[:,1].mean(),(t[-1,1]-t[0,1])/2))
        if len(samples)<12: raise ValueError('No hay suficientes tripletes circulares completos.')
        sample=np.array(samples); rows=sample[:,0]
        if np.ptp(rows)<24: raise ValueError('Evidencia circular concentrada en una parte de la columna.')
        rr=np.arange(30)
        xx=np.polyval(_trend(rows,sample[:,1]),rr)
        gg=np.polyval(_trend(rows,sample[:,2],1),rr)
        yy=np.polyval(_trend(rows,sample[:,3]),rr)
        tilt=np.polyval(_trend(rows,sample[:,4],1),rr)
        if np.any(gg<initial_gap*.66) or np.any(gg>initial_gap*1.55) or np.any(abs(yy-ys)>step*.40):
            raise ValueError('La geometría de círculos contradice las filas.')
        fitted=[]; hits=[]
        for i in range(30):
            expected=np.array([(xx[i]+j*gg[i],yy[i]+j*tilt[i]) for j in (-1,0,1)])
            found=[]; k=0
            near=p[abs(p[:,1]-yy[i])<step*.40]
            for xy in expected:
                d=np.linalg.norm(near[:,:2]-xy,axis=1)
                if len(d) and d.min()<gg[i]*.32:
                    found.append(near[d.argmin(),:2]); k+=1
                else: found.append(xy)
            hits.append(k); fitted.append(found)
        # Do not extrapolate a missing row or column: evidence is distributed
        # over both ends and every row, with at least 75% of all cells present.
        if min(hits)<1 or sum(h>=2 for h in hits)<27 or sum(hits)<70 or hits[0]<2 or hits[-1]<2:
            raise ValueError('La cuadrícula de 30 filas no tiene suficientes círculos reales.')
        if ends and (abs(yy[0]-ends[-1][0])>max(65,step*2.2) or abs(yy[-1]-ends[-1][1])>max(65,step*2.2)):
            raise ValueError('Los límites de columnas no coinciden.')
        ends.append((yy[0],yy[-1]))
        for i,row in enumerate(fitted):
            output.append((str(col*30+i+1),[tuple(map(int,np.round(x))) for x in row]))
    return output


def _reserve_fit(points):
    if not 22<=len(points)<=80: raise ValueError('No se confirma una hoja corta de reservas.')
    if len(points[points[:,1]>omr.HEIGHT*.60])>12: raise ValueError('Contenido circular fuera de la banda de reservas.')
    pts=points[points[:,1]<omr.HEIGHT*.60]
    radius=np.median(pts[:,2]) if len(pts) else 0
    if not 5<=radius<=20: raise ValueError('Radio no verificable.')
    # Pair-derived hypotheses tolerate one damaged circle per row. A full
    # triplet in each column anchors the option indices, so a missing
    # endpoint cannot shift the entire column by one letter.
    rows=[]
    for a,b in itertools.permutations(pts,2):
        delta=b[:2]-a[:2]
        if delta[0]<=0 or abs(delta[1])>radius*1.1: continue
        for jump in (1,2):
            v=delta/jump; g=v[0]
            if not radius*2.35<=g<=radius*4.6: continue
            for start in range(3-jump):
                pred=np.array([a[:2]+(j-start)*v for j in range(3)])
                found=pred.copy(); hits=0; error=0.
                for j,xy in enumerate(pred):
                    distances=np.linalg.norm(pts[:,:2]-xy,axis=1)
                    k=distances.argmin()
                    if distances[k]<=max(2.5,g*.18):
                        hits+=1; error+=distances[k]; found[j]=pts[k,:2]
                if hits<2: continue
                rows.append((hits,error,g,found))
    unique=[]
    for r in sorted(rows,key=lambda z:(-z[0],z[1])):
        if not any(np.linalg.norm(r[3][1]-q[3][1])<min(r[2],q[2])*.27 for q in unique):
            unique.append(r)
    groups=[]
    for triple in itertools.combinations(unique,3):
        q=sorted(triple,key=lambda z:z[3][1,1]); gaps=np.array([v[2] for v in q]); g=float(gaps.mean())
        coords=np.array([v[3][1] for v in q]); d=np.diff(coords[:,1]); hits=sum(v[0] for v in q)
        if hits<7 or not any(v[0]==3 for v in q): continue
        if np.ptp(coords[:,0])>g*.7 or min(d)<g*.65 or max(d)>g*1.65 or abs(d[0]-d[1])>g*.30 or np.ptp(gaps)>g*.28: continue
        score=abs(d[0]-d[1])+np.ptp(gaps)+np.ptp(coords[:,0])*.25+sum(v[1] for v in q)*.2
        groups.append((hits,score,g,np.array([v[3] for v in q])))
    unique=[]
    for r in sorted(groups,key=lambda z:(-z[0],z[1])):
        if not any(np.linalg.norm(r[3][:,1].mean(0)-q[3][:,1].mean(0))<r[2]*.35 for q in unique):
            unique.append(r)
    fits=[]
    for triple in itertools.combinations(unique[:50],3):
        q=sorted(triple,key=lambda z:z[3][:,1,0].mean()); g=np.mean([v[2] for v in q]); centers=np.array([v[3][:,1].mean(0) for v in q]); dx=np.diff(centers[:,0])
        hits=sum(v[0] for v in q)
        if hits<23 or min(dx)<7.5*g or max(dx)>12.5*g or max(dx)>1.30*min(dx) or np.ptp(centers[:,1])>2.6*g or np.ptp(centers[:,0])<omr.WIDTH*.34: continue
        fits.append((-hits,sum(v[1] for v in q)+abs(dx[0]-dx[1])*.08,q))
    if not fits: raise ValueError('No se confirman las nueve reservas por círculos.')
    q=min(fits,key=lambda z:z[:2])[2]
    return [(f'R{col*3+i+1}',[tuple(map(int,np.round(p))) for p in row]) for col,(_,_,_,block) in enumerate(q) for i,row in enumerate(block)]


def reserve_positions(view,points=None):
    if points is not None: return _reserve_fit(points)
    for radius,threshold in (((6,14),18),((5,19),18),((4,12),16),((8,20),16)):
        try: return _reserve_fit(circles(view,radius,threshold))
        except ValueError: pass
    raise ValueError('No se confirman las nueve reservas por círculos.')

def recover(raw,aligned):
    """Try independent proposals, including a content rectification."""
    has_main=False
    for view in (raw,aligned):
        bars=headers(omr.geometry_gray(view))
        if bars is None: bars=header_group(view)
        if bars is not None:
            has_main=True
            for candidate in (view,):
                try:
                    positions=main_positions(candidate,bars=bars)
                    return candidate,omr.scan_legacy_photo(candidate,positions,strict_color=True)
                except (ValueError,cv.error,IndexError): pass
            try:
                candidate=normalize_headers(view,bars)
                positions=main_positions(candidate)
                return candidate,omr.scan_legacy_photo(candidate,positions,strict_color=True)
            except (ValueError,cv.error,IndexError): pass
    if has_main: raise ValueError("No se confirma la cuadrícula principal.")
    for view in (raw,aligned):
        try:
            positions=reserve_positions(view)
            return view,omr.scan_legacy_photo(view,positions,strict_color=True)
        except (ValueError,cv.error,IndexError): pass
    raise ValueError('El lector de círculos no pudo confirmar una cuadrícula completa.')
