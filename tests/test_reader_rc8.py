"""Independent geometry and WebP integration regressions."""
import unittest
from unittest.mock import patch
from io import BytesIO
import cv2 as cv
import numpy as np
from PIL import Image
from agora import omr, optical_consensus as consensus
from agora.grading import ExamConfig
from agora.omr_ui import ReadWorker
from test_reader_rc6 import sheet
from test_legacy_rc5 import reserve

class ReaderRC8Tests(unittest.TestCase):
    def assert_main(self,marks,key,min_correct=80):
        self.assertEqual([m.number for m in marks],[str(i) for i in range(1,121)])
        read=[omr.proposed(m) for m in marks]
        self.assertEqual([],[(i+1,a,b) for i,(a,b) in enumerate(zip(read,key)) if a and a!=b])
        self.assertGreaterEqual(sum(a==b for a,b in zip(read,key)),min_correct)

    def test_independent_new_main(self):
        im,key,_=sheet(32185,True,1.,285)
        # Force the old engine to fail; this must reach the new path.
        with patch('agora.omr._automatic_page',side_effect=ValueError('Previous detector unavailable')):
            _,marks=omr.automatic_page(im,120,9,3)
        self.assert_main(marks,key)

    def test_independent_monochrome_print(self):
        im,key,_=sheet(32186,False,1.,285)
        _,marks=consensus.recover(im,im)
        self.assert_main(marks,key,110)

    def test_incomplete_main_rejected(self):
        im,_,_=sheet(32185,True,1.,285)
        im[:,850:]=245
        with self.assertRaises(ValueError): consensus.recover(im,im)

    def test_independent_reserve_missing_circle(self):
        # The geometry is recovered from the eight remaining complete/partial
        # rows, not from hard-coded image coordinates.
        im,_=reserve(warm=False,print_color=True)
        points=consensus.circles(im,(6,14),18)
        pos=consensus.reserve_positions(im,points)
        x,y=pos[4][1][0]
        points=points[np.linalg.norm(points[:,:2]-[x,y],axis=1)>13]
        alt=consensus.reserve_positions(im,points)
        self.assertEqual([n for n,_ in alt],[f'R{i}' for i in range(1,10)])
        self.assertLess(max(np.linalg.norm(np.array(a)-np.array(b)) for (_,a),(_,b) in zip(pos,alt)),7)

    def test_webp_worker_repeat(self):
        im,key,_=sheet(218,False,1.,285)
        bio=BytesIO(); Image.fromarray(im).save(bio,format='WEBP',lossless=True)
        data=bio.getvalue()
        self.assertIn('.webp',omr.RESPONSE_EXTENSIONS)
        self.assertTrue(np.array_equal(omr.decode('hoja.webp',data)[0],im))
        worker=ReadWorker([('hoja.webp',data),('repetida.webp',data)],ExamConfig(questions=120,reserves=9,options=3))
        worker.run()
        self.assertIsNone(worker.failure)
        self.assertEqual(worker.errors,[])
        self.assertEqual(len(worker.results),2)
        for _,_,marks,_ in worker.results: self.assert_main(marks,key,85)
        self.assertEqual(worker.results[0][2],worker.results[1][2])
