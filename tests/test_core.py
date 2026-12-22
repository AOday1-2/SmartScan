import io
import unittest
import cv2
import numpy as np
from pypdf import PdfReader
from scanner.contour_detection import order_points
from scanner.pipeline import analyze,rectify
from scanner.enhancement import enhance_document,remove_shadows
from scanner.pdf_export import generate_pdf
from scanner.ocr import languages,extract_text,searchable_pdf
from experiments.evaluation import iou

class ScannerTests(unittest.TestCase):
    def test_corner_regression(self):
        p=np.array([[53,45],[167,11],[348,230],[385,361]],np.float32)
        q=order_points(p)
        self.assertTrue(cv2.isContourConvex(q))
        self.assertEqual(len(np.unique(q,axis=0)),4)
        self.assertAlmostEqual(iou(q,p),1.,places=5)
    def test_bad_corners(self):
        with self.assertRaises(ValueError):order_points([[0,0],[0,0],[1,1],[4,4]])
    def test_detect_and_warp(self):
        image=cv2.imread("experiments/test_images/normal_01.jpg")
        a=analyze(image)
        self.assertIsNotNone(a.detection.corners)
        out=rectify(image,a.detection.corners)
        self.assertGreater(min(out.shape[:2]),100)
    def test_uniform_shadow(self):
        g=np.full((100,100),200,np.uint8)
        self.assertGreater(remove_shadows(g).mean(),200)
    def test_all_modes(self):
        image=np.full((100,120,3),220,np.uint8)
        for mode in ["Auto Enhance","Original Color","Enhanced Color","Original Grayscale","CLAHE","Adaptive Threshold","Shadow Removal"]:
            out=enhance_document(image,mode)
            self.assertEqual(out.shape[:2],image.shape[:2])
        self.assertEqual(enhance_document(image,"Original Color").ndim,3)
    def test_pdf(self):
        a=np.zeros((120,200),np.uint8);b=np.zeros((200,120,3),np.uint8)
        p=PdfReader(io.BytesIO(generate_pdf([a,b],auto_orientation=True)))
        self.assertEqual(len(p.pages),2)
        self.assertGreater(float(p.pages[0].mediabox.width),float(p.pages[0].mediabox.height))
    def test_ocr(self):
        try: available=languages()
        except Exception:self.skipTest("Tesseract not installed")
        if "eng" not in available:self.skipTest("English pack unavailable")
        im=np.full((300,900,3),255,np.uint8)
        cv2.putText(im,"SMARTSCAN TEST",(30,155),cv2.FONT_HERSHEY_SIMPLEX,2,(0,0,0),4,cv2.LINE_AA)
        self.assertIn("SMARTSCAN",extract_text(im).upper())
        p=PdfReader(io.BytesIO(searchable_pdf([im,im])))
        self.assertEqual(len(p.pages),2)
        self.assertIn("SMARTSCAN",p.pages[0].extract_text().upper())
if __name__=="__main__":unittest.main()
