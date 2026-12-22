"""Regressions for color retention, original-file decoding and manual crop ordering."""
import io, unittest
from pathlib import Path
import cv2
import numpy as np
from PIL import Image
from pypdf import PdfReader
from scanner.quality import decode_original, enhance_full, full_coordinates, process, DEFAULT_SETTINGS
from scanner.session import new_page, rotate_editor, page_image
from scanner.exports import export_pdf

class Regressions(unittest.TestCase):
    def test_manual_point_identity(self):
        # First handle deliberately not the smallest x+y. Its mapped top-left
        # color must remain the top-left of the user's final scan.
        image = np.full((400,400,3), 230,np.uint8)
        pts=[[.50,.12],[.88,.52],[.38,.91],[.10,.40]]
        pts=pts[1:]+pts[:1]
        q=full_coordinates(pts,image.shape)
        cv2.circle(image,tuple(np.round(q[0]).astype(int)),18,(25,35,220),-1)
        flat,_,_=process(image,pts,dict(DEFAULT_SETTINGS,mode="Original color",noise=0,sharpness=0,auto_orientation=False))
        self.assertGreater(int(flat[0,0,2]),int(flat[0,0,0])+80)

    def test_reject_counterclockwise(self):
        with self.assertRaises(ValueError):
            full_coordinates([[0,0],[0,1],[1,1],[1,0]],(500,500))

    def test_four_rotations_retain_crop_and_original(self):
        raw=Path("assets/sample_images/perspective_03.jpg").read_bytes()
        page=new_page(raw,"sample.jpg")
        original_points=np.array(page["points"])
        original_image=page_image(page)
        for _ in range(4): rotate_editor(page)
        np.testing.assert_allclose(page["points"],original_points,atol=1e-10)
        self.assertTrue(np.array_equal(page_image(page),original_image))
        self.assertEqual(raw,page["raw"])

    def test_color_auto_enhancement(self):
        image=np.full((700,500,3),210,np.uint8)
        image[:,:250]=130
        cv2.rectangle(image,(360,250),(430,320),(15,20,220),-1)
        output=enhance_full(image,noise=0)
        self.assertEqual(output.shape,image.shape)
        self.assertGreater(int(output[280,390,2])-int(output[280,390,0]),40)
        self.assertLess(abs(int(output[100,100,0])-int(output[100,350,0])),30)
        gray=enhance_full(np.full((300,400,3),200,np.uint8),noise=0)
        self.assertEqual(gray.ndim,2)

    def test_heif_full_size(self):
        try: import pillow_heif
        except ImportError: self.skipTest("Optional pillow-heif not installed")
        source=Image.new("RGB",(640,480),(100,150,200))
        buf=io.BytesIO();source.save(buf,format="HEIF",quality=95)
        img=decode_original(buf.getvalue())
        self.assertEqual(img.shape,(480,640,3))
        self.assertLess(np.abs(img[20,20].astype(int)-[200,150,100]).max(),10)

    def test_lossless_pdf_embedded_pixels(self):
        image=np.random.default_rng(12).integers(0,256,(340,500,3),dtype=np.uint8)
        doc=PdfReader(io.BytesIO(export_pdf([image],"A4","High quality")))
        img=doc.pages[0].images[0].image
        self.assertEqual(img.size,(500,340))
        np.testing.assert_array_equal(np.asarray(img.convert("RGB")),image[:,:,::-1])

if __name__=="__main__": unittest.main()
