"""Known-answer fixtures generated independently of the recognition algorithm."""
import unittest
from dataclasses import replace
import cv2 as cv
import numpy as np
from agora import omr,ink_review
from test_reader_rc6 import sheet

class InkReviewTests(unittest.TestCase):
    def test_recover_pending_without_ambiguous_marks(self):
        for color in (True,False):
            with self.subTest(color=color):
                im,key,centers=sheet(97563,color,1.,285)
                pos=[(str(i+1),row) for i,row in enumerate(centers)]
                blank=[i for i,k in enumerate(key) if k=='-']
                bad=blank[:3]
                x,y=map(int,centers[bad[0]][0]); cv.line(im,(x-6,y-6),(x+6,y+6),(175,17,25),3)
                x,y=map(int,centers[bad[1]][0]); cv.putText(im,'B',(x-42,y+4),cv.FONT_HERSHEY_SIMPLEX,.45,(10,25,130),2,cv.LINE_AA)
                for x,y in centers[bad[2]][:2]:
                    x,y=int(x),int(y); cv.line(im,(x-6,y-6),(x+6,y+6),(10,25,130),3)
                original=omr.scan_repeated_rows(im,pos)
                forced=[replace(m,suggestion='',status='Tinta dudosa · revisar',scores=(0,0,0),red=(0,0,0)) for m in original]
                result=ink_review.refine(im,pos,forced)
                predictions=[omr.proposed(m) for m in result]
                self.assertTrue(all(not predictions[i] for i in bad),[(i,predictions[i]) for i in bad])
                wrong=[(i+1,a,b) for i,(a,b) in enumerate(zip(predictions,key)) if i not in bad and a and a!=b]
                self.assertEqual(wrong,[])
                self.assertGreaterEqual(sum(predictions[i]=='-' for i in blank if i not in bad),len(blank)-8)
                self.assertGreater(sum(a==b for i,(a,b) in enumerate(zip(predictions,key)) if i not in bad),90)
