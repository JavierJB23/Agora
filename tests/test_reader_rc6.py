"""New generated sheets: seed determines geometry and answers, not the reader."""
import unittest
from unittest.mock import patch
import cv2 as cv
import numpy as np
from agora import omr
from agora.legacy_recovery import recover,header_group


def sheet(seed,color=True,relative_scale=1.,top=285):
    rng=np.random.default_rng(seed)
    im=np.full((omr.HEIGHT,omr.WIDTH,3),245,np.uint8)
    ink=(98,34,65) if color else (45,45,45)
    pitch=250*relative_scale; width=210*relative_scale; gap=29*relative_scale
    expected=[]; centers=[]
    for col in range(4):
        hx=595+(col-1.5)*pitch
        hy=top+col*4
        cv.rectangle(im,(round(hx-width/2),round(hy-12*relative_scale)),(round(hx+width/2),round(hy+12*relative_scale)),ink,-1)
        cv.putText(im,'OPCIONES',(round(hx-20*relative_scale),round(hy+4)),cv.FONT_HERSHEY_SIMPLEX,.45*relative_scale,(245,245,245),1,cv.LINE_AA)
        for i in range(30):
            y=round(hy+27*relative_scale+i*34*relative_scale)
            x=hx+25*relative_scale
            if i%2: cv.rectangle(im,(round(hx-width/2),round(y-16*relative_scale)),(round(hx+width/2),round(y+16*relative_scale)),(222,222,222),-1)
            n=str(col*30+i+1)
            cv.putText(im,n,(round(hx-width*.43),y+4),cv.FONT_HERSHEY_SIMPLEX,.43*relative_scale,ink,1,cv.LINE_AA)
            pts=[]
            for j in range(3):
                xx=round(x+(j-1)*gap); pts.append((xx,y))
                cv.circle(im,(xx,y),max(4,round(9*relative_scale)),ink,max(1,round(2*relative_scale)),cv.LINE_AA)
                cv.putText(im,'ABC'[j],(xx-3,y+4),cv.FONT_HERSHEY_SIMPLEX,.31*relative_scale,ink,1,cv.LINE_AA)
            j=int(rng.integers(0,4))
            if j<3:
                xx,yy=pts[j]; r=max(3,round(6*relative_scale))
                for dy in (-r,r): cv.line(im,(xx-r,yy+dy),(xx+r,yy-dy),(13,28,125),max(2,round(3*relative_scale)),cv.LINE_AA)
            expected.append('ABC'[j] if j<3 else '-'); centers.append(pts)
    return im,expected,np.array(centers)


def camera(im,seed):
    rng=np.random.default_rng(seed); h,w=im.shape[:2]
    # Uneven light, colour cast, independently changing perspective.
    sy,sx=np.mgrid[0:h,0:w]; shade=.78+.15*sx/w-.20*sy/h
    im=np.clip(im.astype(np.float32)*shade[...,None]*np.array([1.,.96,.89]),0,255).astype(np.uint8)
    quad=np.float32([[rng.integers(10,40),rng.integers(0,20)],[w-20,rng.integers(8,38)],[w-5,h-25],[10,h-8]])
    im=cv.warpPerspective(im,cv.getPerspectiveTransform(omr.full_corners(im),quad),(w,h),borderValue=(58,72,78))
    im=cv.GaussianBlur(im,(3,3),.55)
    ok,encoded=cv.imencode('.jpg',cv.cvtColor(im,cv.COLOR_RGB2BGR),[cv.IMWRITE_JPEG_QUALITY,75])
    assert ok
    return cv.cvtColor(cv.imdecode(encoded,cv.IMREAD_COLOR),cv.COLOR_BGR2RGB)


class ReaderRC6Tests(unittest.TestCase):
    def assert_read(self,marks,key,min_correct=102):
        self.assertEqual([m.number for m in marks],[str(i) for i in range(1,121)])
        read=[omr.proposed(m) for m in marks]
        self.assertFalse([(i+1,a,b) for i,(a,b) in enumerate(zip(read,key)) if a and a!=b])
        self.assertGreaterEqual(sum(a==b for a,b in zip(read,key)),min_correct)

    def test_displaced_scaled_new_sheet(self):
        im,key,_=sheet(614,False,.69,95)
        # Directly exercise new recovery, unlike old fixed-height detectors.
        view,marks=recover(im,im)
        self.assert_read(marks,key,100)

    def test_upside_down_new_sheet(self):
        im,key,_=sheet(921,True,1.,285)
        _,marks=omr.automatic_page(cv.rotate(im,cv.ROTATE_180),120,9,3)
        self.assert_read(marks,key,90)

    def test_new_camera_variations(self):
        for seed,color,scale,top,minimum in ((126,False,.78,80,96),(502,False,.90,180,76),(137,True,.85,135,80)):
            with self.subTest(seed=seed):
                im,key,_=sheet(seed,color,scale,top)
                photo=camera(im,seed+21)
                original=photo.copy()
                _,marks=omr.automatic_page(photo,120,9,3)
                self.assert_read(marks,key,minimum)
                self.assertTrue(np.array_equal(photo,original))

    def test_shifted_reserves_and_repeat(self):
        from test_legacy_rc5 import reserve
        im,_=reserve(warm=False,print_color=False)
        expected=['A','A','-','B','B','-','C','C','-']
        for scale,dy in ((.8,400),(.65,500),(.8,400)):
            mat=np.float32([[scale,0,(omr.WIDTH-omr.WIDTH*scale)/2],[0,scale,dy]])
            photo=cv.warpAffine(im,mat,(omr.WIDTH,omr.HEIGHT),borderValue=(235,235,235))
            _,marks=recover(photo,photo)
            self.assertEqual([m.number for m in marks],[f'R{i}' for i in range(1,10)])
            self.assertEqual([omr.proposed(m) for m in marks],expected)

    def test_recovered_strike_requires_review(self):
        im,key,centers=sheet(614,False,.69,95)
        row=centers[0]; a,b=row[0],row[-1]; g=int((b[0]-a[0])/2)
        cv.line(im,(int(a[0])-2*g,int(a[1])),(int(b[0])+g//2,int(b[1])),(155,15,20),2)
        _,marks=recover(im,im)
        self.assertIn('Posible anulada',marks[0].status)
        self.assertEqual(omr.proposed(marks[0]),'')

    def test_missing_column_not_invented(self):
        im,_,_=sheet(614,False,.69,95)
        im[:,800:]=245
        with self.assertRaises(ValueError): recover(im,im)

    def test_ocr_conflict_tries_next_orientation(self):
        from agora.omr import Mark
        im=np.full((800,600,3),255,np.uint8); im[0,0]=0
        marks=[Mark('1','A','Azul detectado',(50,0,0),(0,0,0),(10,10,50,35))]
        # The first route returns plausible geometry but OCR rejects it.
        with patch('agora.omr._automatic_page',return_value=(im,marks)) as detect,patch('agora.number_ocr.verify',side_effect=[(marks,0,0,['1']),(marks,1,0,[])]) as verify:
            _,out=omr.automatic_page(im,1,0,4,verify_ocr=True)
        self.assertEqual(out,marks); self.assertEqual(detect.call_count,2); self.assertEqual(verify.call_count,2)
