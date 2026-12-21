"""Independent mark review for repeated circular answer cells.

Build local paper/print references from this sheet, align individual cells,
and compare chromatic and spatial ink evidence. No answers or photo IDs are
learned or persisted. Only supplement a pending reading when all witnesses
agree; handwritten corrections remain reviewable.
"""
from dataclasses import replace
import cv2 as cv
import numpy as np

SIZE=45
MID=(SIZE-1)/2
Y,X=np.mgrid[:SIZE,:SIZE]
DISK=(X-MID)**2+(Y-MID)**2<=17**2
CORE=(X-MID)**2+(Y-MID)**2<=12**2
KERNEL=np.ones((3,3),np.uint8)


def patches(im,positions):
    results=[]
    for _,row in positions:
        pts=np.asarray(row,float)
        if len(pts)!=3: return None
        v=(pts[-1]-pts[0])/2; gap=np.linalg.norm(v)
        if not 13<=gap<=65: return None
        u=v/gap; n=np.array([-u[1],u[0]])
        # 0.90 pitch wide: includes the printed outline and some clear paper
        # but excludes the adjacent option and the next question.
        factor=gap*.90/(SIZE-1)
        cells=[]
        for center in pts:
            origin=center-MID*factor*(u+n)
            map_=np.float32([[factor*u[0],factor*n[0],origin[0]],[factor*u[1],factor*n[1],origin[1]]])
            cell=cv.warpAffine(im,map_,(SIZE,SIZE),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_CONSTANT,borderValue=(235,235,235))
            cells.append(cell)
        results.append(cells)
    return np.asarray(results)


def features(p):
    a=p.astype(np.float32)
    R,G,B=np.moveaxis(a,-1,0)
    # Paper was balanced on the page first; remove remaining per-cell
    # brightness differences, including alternating grey row backgrounds.
    local=np.percentile(a,85,axis=(-3,-2),keepdims=True)
    a=np.clip(a*235/np.maximum(local,85),0,255)
    R,G,B=np.moveaxis(a,-1,0)
    gray=.299*R+.587*G+.114*B
    darkness=np.clip((220-gray)/130,0,1).astype(np.float32)
    blue=np.clip(np.minimum(B-R,B-G)/45,0,1)*np.clip((215-gray)/80,0,1)
    red=np.clip(np.minimum(R-G,R-B)/65,0,1)*np.clip((215-gray)/80,0,1)
    return darkness,blue.astype(np.float32),red.astype(np.float32)


def mean(a,mask=DISK):
    return float(np.mean(a[mask]))


def aligned_distance(target,ref):
    # A small offset is normal for the detector; align by printed outline.
    # Do not let a large dark cross determine the alignment.
    inner=ref[2:-2,2:-2]
    response=cv.matchTemplate(target,inner,cv.TM_SQDIFF)
    yy,xx=np.unravel_index(np.argmin(response),response.shape)
    M=np.float32([[1,0,xx-2],[0,1,yy-2]])
    return cv.warpAffine(ref,M,(SIZE,SIZE),flags=cv.INTER_LINEAR,borderMode=cv.BORDER_CONSTANT,borderValue=0),M


def reference_bank(dark,blue,red):
    # Each letter has different printed strokes. Select cleanest-looking
    # cells of each type, requiring a repeated shape, not merely low ink.
    n=len(dark)
    if n<9: return None
    banks=[]
    for j in range(3):
        scores=[mean(dark[i,j])+1.8*mean(blue[i,j])+.7*mean(red[i,j]) for i in range(n)]
        ids=np.argsort(scores)[:max(3,min(16,n//3))]
        samples=[]
        for i in ids:
            if mean(blue[i,j])>.035 or mean(dark[i,j])<.025: continue
            samples.append((dark[i,j],blue[i,j],red[i,j]))
        if len(samples)<3: return None
        # Pick a medoid: suppress outliers (e.g. faint pen, damaged rim).
        med=np.median([s[0] for s in samples],axis=0).astype(np.float32)
        ranked=[]
        for d,b,r in samples:
            rr,_=aligned_distance(d,med)
            ranked.append((mean(abs(d-rr)),d,b,r))
        ranked.sort(key=lambda t:t[0])
        if ranked[0][0]>.13: return None
        take=ranked[:max(3,min(8,len(ranked)))]
        banks.append([(d,b,r) for _,d,b,r in take])
    return banks


def compare(d,b,r,refs):
    best=None
    for template,tb,tr in refs:
        aligned,M=aligned_distance(d,template)
        dist=mean(abs(d-aligned))
        if best is None or dist<best[0]:
            best=(dist,aligned,cv.warpAffine(tb,M,(SIZE,SIZE)),cv.warpAffine(tr,M,(SIZE,SIZE)))
    dist,ref,bref,rref=best
    # A one-pixel tolerance absorbs interpolation/outline alignment without
    # treating the core of a handwritten mark as printed material.
    ink=np.maximum(d-cv.dilate(ref,KERNEL)-.10,0)
    cblue=np.maximum(b-cv.dilate(bref,KERNEL)-.06,0)
    cred=np.maximum(r-cv.dilate(rref,KERNEL)-.07,0)
    return dict(shape=dist,ink=mean(ink),core=mean(ink,CORE),blue=mean(cblue),
                blue_core=mean(cblue,CORE),red=mean(cred),dark=mean(d),
                blue_abs=mean(b),red_abs=mean(r))


def decision(v):
    # Genuine empty: shape close to several same-letter print samples and
    # neither coloured nor unexplained dark stroke. Red-only is not blank.
    blank=((v['shape']<.155 and v['ink']<.018 and v['core']<.031 and v['red']<.020
            or v['shape']<.205 and v['ink']<.009 and v['core']<.014 and v['red']<.028)
           and v['blue']<.012 and v['blue_core']<.024)
    # Blue must be spatially distinct from the repeated printed glyph.
    marked=(v['blue']>.030 and v['blue_core']>.045 and
            (v['ink']>.022 or v['core']>.040 or v['blue_core']>.12))
    # Clear red annotation, possibly with blue: never treat as empty.
    red=v['red']>.035 and (v['ink']>.020 or v['core']>.035)
    return blank,marked,red


def analyze(balanced,positions):
    p=patches(balanced,positions)
    if p is None: return None
    d,b,r=features(p); bank=reference_bank(d,b,r)
    if bank is None: return None
    return [[compare(d[i,j],b[i,j],r[i,j],bank[j]) for j in range(3)] for i in range(len(d))]


def annotated_margin(im,row):
    pts=np.asarray(row,float)
    u=(pts[-1]-pts[0])/2; g=np.linalg.norm(u)
    if g<13: return True
    u/=g; n=np.array([-u[1],u[0]])
    # Left gap after the printed number and right gap after last option:
    # protect handwritten B, notes and cancellation signs outside bubbles.
    for center,shift in ((pts[0],-1.6),(pts[-1],.86)):
        origin=center+shift*g*u-.36*g*n
        k=g/32
        mat=np.float32([[k*u[0],k*n[0],origin[0]],[k*u[1],k*n[1],origin[1]]])
        cell=cv.warpAffine(im,mat,(32,24),flags=cv.INTER_LINEAR|cv.WARP_INVERSE_MAP,borderMode=cv.BORDER_CONSTANT,borderValue=(235,235,235)).astype(np.int16)
        R,G,B=np.moveaxis(cell,-1,0)
        # Ignore occasional pixels from print/compression, require a stroke.
        mask=((B-R>12)&(B-G>12)&(G<180)).astype(np.uint8)
        count,_,stats,_=cv.connectedComponentsWithStats(mask,8)
        if count>1 and max(stats[1:,cv.CC_STAT_AREA])>=9: return True
    return False

def refine(balanced,positions,marks):
    from .omr import proposed
    if all(proposed(m) and proposed(m)!='-' for m in marks): return marks
    try: stats=analyze(balanced,positions)
    except (cv.error,ValueError,IndexError,TypeError,FloatingPointError):
        return marks
    if stats is None or len(stats)!=len(marks): return marks
    out=[]
    for (_,row),m,vs in zip(positions,marks,stats):
        if proposed(m)=='-' and annotated_margin(balanced,row):
            out.append(replace(m,suggestion='',status='Tinta dudosa · anotación junto al número · revisar')); continue
        if proposed(m) or 'Posible anulada' in m.status:
            out.append(m); continue
        decisions=[decision(v) for v in vs]
        blue=[i for i,(_,yes,_) in enumerate(decisions) if yes]
        if all(empty for empty,_,_ in decisions):
            # Preserve review on a row with probable red or strong blue
            # from the existing detector, even if the learned shapes match.
            if max(m.red)<=20 and max(m.scores)<15 and not annotated_margin(balanced,row):
                m=replace(m,suggestion='-',status='En blanco · contornos y tinta verificados')
        elif len(blue)==1 and 'varias marcas' not in m.status and not annotated_margin(balanced,row):
            j=blue[0]
            others=[i for i in range(3) if i!=j]
            # Other cells must be clean or clearly red corrections, not
            # unexplained dark pen, dual blue or an unreadable outline.
            if not decisions[j][2] and all(decisions[i][0] or
                        (decisions[i][2] and vs[i]['blue']<.014 and vs[i]['blue_core']<.028)
                        for i in others):
                m=replace(m,suggestion='ABC'[j],status='Azul detectado · contraste y forma verificados')
        elif m.suggestion in ('A','B','C') and 'Azul débil' in m.status and not annotated_margin(balanced,row):
            j='ABC'.index(m.suggestion); v=vs[j]; others=[i for i in range(3) if i!=j]
            # Weak chroma: only reinforce the original reader when the
            # extra stroke is unmistakable and other options are clean.
            if (v['shape']>.15 and v['ink']>.045 and v['core']>.075 and v['blue_abs']>.012
                and v['blue_abs']>max(vs[i]['blue_abs'] for i in others)+.010 and v['red']<.018
                and all(decisions[i][0] or (decisions[i][2] and vs[i]['blue_abs']<.010) for i in others)):
                m=replace(m,status='Azul detectado · contraste y forma verificados')
        out.append(m)
    return out
