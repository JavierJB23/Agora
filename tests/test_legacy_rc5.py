import unittest
import cv2 as cv
import numpy as np
from agora import omr, legacy_lattice
from agora.grading import ExamConfig

def reserve(warm=True,print_color=True):
    # Three blocks of three rows, deliberately higher and closer together
    # than the original fixed coordinates; not a known rendered reference.
    im=np.full((omr.HEIGHT,omr.WIDTH,3),235,np.uint8)
    ink=(110,45,68) if print_color else (65,65,65)
    positions=[]
    for col in range(3):
        for row in range(3):
            y=135+row*32+col*4
            x=200+col*325
            pts=[(x+j*32,y) for j in range(3)]
            positions.append((f'R{col*3+row+1}',pts))
            for j,(xx,yy) in enumerate(pts):
                cv.circle(im,(xx,yy),10,ink,2)
                cv.putText(im,'ABC'[j],(xx-4,yy+4),cv.FONT_HERSHEY_SIMPLEX,.32,ink,1,cv.LINE_AA)
            if row!=2:
                xx,yy=pts[col]
                cv.line(im,(xx-6,yy-6),(xx+6,yy+6),(15,30,125),3); cv.line(im,(xx-6,yy+6),(xx+6,yy-6),(15,30,125),3)
    if warm:
        shade=np.linspace(.98,.67,omr.HEIGHT)[:,None,None]
        im=np.clip(im.astype(float)*shade*np.array([1.,.94,.83]),0,255).astype(np.uint8)
    return im,positions

class LegacyRC5Tests(unittest.TestCase):
    def test_four_independent_header_anchored_columns(self):
        im=np.full((omr.HEIGHT,omr.WIDTH,3),235,np.uint8)
        expected=[]
        for c,hx in enumerate((175,425,675,925)):
            hy=285+c*7
            cv.rectangle(im,(hx-105,hy-13),(hx+105,hy+13),(100,35,65),-1)
            cv.putText(im,'OPCIONES',(hx-18,hy+4),cv.FONT_HERSHEY_SIMPLEX,.45,(235,235,235),1,cv.LINE_AA)
            for i in range(30):
                y=hy+30+int(i*(34+c*.17)+.02*i*(i-29))
                x=hx+25+round(i*.22*(c-1))
                pts=[(x+j*29,y) for j in (-1,0,1)]
                expected.append(pts)
                for j,(xx,yy) in enumerate(pts):
                    cv.circle(im,(xx,yy),9,(110,45,68),2)
                    cv.putText(im,'ABC'[j],(xx-4,yy+4),cv.FONT_HERSHEY_SIMPLEX,.30,(110,45,68),1,cv.LINE_AA)
        found=legacy_lattice.main_positions(im)
        self.assertEqual([n for n,_ in found],[str(i) for i in range(1,121)])
        self.assertLessEqual(np.max(abs(np.array([p for _,p in found])-np.array(expected))),6)

    def test_short_reserve_geometry_and_blue_on_bw_print(self):
        for color in (True,False):
            im,expected=reserve(print_color=color)
            detected=legacy_lattice.reserve_positions(im)
            self.assertEqual([n for n,_ in detected],[n for n,_ in expected])
            self.assertLessEqual(np.max(abs(np.array([p for _,p in detected])-np.array([p for _,p in expected]))),6)
            values=[omr.proposed(m) for m in omr.scan_legacy_photo(im,detected)]
            self.assertEqual(values,['A','A','-','B','B','-','C','C','-'])
    def test_repeated_rotated_reserves(self):
        im,_=reserve(); config=ExamConfig()
        results=[]
        for image in (cv.rotate(im,cv.ROTATE_90_COUNTERCLOCKWISE),im,cv.rotate(im,cv.ROTATE_90_COUNTERCLOCKWISE)):
            # Use universal geometry directly, independently of local OCR installation.
            _,marks=omr.automatic_page(image,config.questions,config.reserves,config.options)
            self.assertEqual([m.number for m in marks],[f'R{i}' for i in range(1,10)])
            results.append([omr.proposed(m) for m in marks])
        self.assertEqual(results[0],results[2])
        self.assertEqual(results[1],results[2])
    def test_missing_reserve_block_rejected(self):
        im,_=reserve(); im[:,820:]=235
        with self.assertRaises(ValueError): legacy_lattice.reserve_positions(im)
    def test_black_mark_not_silently_blank_and_double_review(self):
        im,pos=reserve(warm=False,print_color=False)
        for i,k in ((2,1),(3,2)):
            x,y=pos[i][1][k]; color=(20,20,20) if i==2 else (15,30,125)
            cv.line(im,(x-7,y-7),(x+7,y+7),color,3); cv.line(im,(x-7,y+7),(x+7,y-7),color,3)
        m=omr.scan_legacy_photo(im,pos)
        self.assertEqual(omr.proposed(m[2]),''); self.assertEqual(omr.proposed(m[3]),'')
