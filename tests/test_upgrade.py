import unittest,io
from pathlib import Path
import cv2,numpy as np
from PIL import Image
from pypdf import PdfReader
from zipfile import ZipFile
from scanner.quality import decode_original,quality_metrics,full_coordinates,enhance_full,process,MODES,DEFAULT_SETTINGS,suggest
from scanner.session import new_page,update_page,current,reorder,output_array,rotate_editor,page_image
from scanner.exports import export_pdf,export_zip

class UpgradeTests(unittest.TestCase):
    def test_exif(self):
        im=Image.new("RGB",(400,300),"white");exif=im.getexif();exif[274]=6
        buf=io.BytesIO();im.save(buf,"JPEG",exif=exif)
        self.assertEqual(decode_original(buf.getvalue()).shape[:2],(400,300))
    def test_resolution_and_geometry(self):
        a=np.full((1800,2400,3),225,np.uint8)
        pts=[[0,0],[1,0],[1,1],[0,1]]
        flat,out,_=process(a,pts,dict(DEFAULT_SETTINGS,mode="Original color",noise=0,sharpness=0,auto_orientation=False))
        self.assertEqual(flat.shape,a.shape);self.assertTrue(np.array_equal(out,a))
        with self.assertRaises(ValueError):full_coordinates([[0,0],[1,1],[1,0],[0,1]],a.shape)
    def test_quality_modes(self):
        g=np.full((720,540,3),230,np.uint8)
        cv2.putText(g,"DOCUMENT TEXT",(35,180),cv2.FONT_HERSHEY_SIMPLEX,1.2,(25,25,25),3)
        g[:,:270]=np.uint8(g[:,:270]*.55)
        for m in MODES:
            out=enhance_full(g,mode=m);self.assertEqual(out.shape[:2],g.shape[:2])
        self.assertTrue(quality_metrics(np.full((300,300,3),200,np.uint8))["warnings"])
    def test_session_and_exports(self):
        data=Path("assets/sample_images/normal_01.jpg").read_bytes()
        a=new_page(data,"first.jpg");b=new_page(data,"second.jpg")
        a["settings"]["auto_orientation"]=False;b["settings"]["auto_orientation"]=False
        b["settings"]["mode"]="Black and white"
        pages=[a,b];self.assertTrue(update_page(a));self.assertFalse(update_page(a))
        update_page(b);self.assertTrue(current(b));reorder(pages,[b["id"],a["id"]])
        self.assertEqual(pages[0]["name"],"second.jpg")
        images=[output_array(p) for p in pages]
        for paper in ["A4","Letter","Original dimensions"]:
            for q in ["High quality","Compressed"]:
                pdf=PdfReader(io.BytesIO(export_pdf(images,paper,q)));self.assertEqual(len(pdf.pages),2)
        original=PdfReader(io.BytesIO(export_pdf(images,"Original dimensions")))
        self.assertAlmostEqual(float(original.pages[0].mediabox.width),images[0].shape[1]*72/300,places=2)
        archive=ZipFile(io.BytesIO(export_zip([p["output"] for p in pages])))
        self.assertEqual(archive.read("page_001.png"),b["output"])
        a["settings"]["brightness"]=10;self.assertFalse(current(a));self.assertTrue(current(b))
        old=a["shape"];rotate_editor(a);self.assertEqual(a["shape"],old[::-1]);self.assertEqual(a["raw"],data);self.assertEqual(page_image(a).shape[:2],old[::-1]);self.assertTrue(current(b))
    def test_detect_angle_lighting_resolution(self):
        for name in ["normal_01.jpg","perspective_03.jpg","shadow_03.jpg"]:
            im=cv2.imread("assets/sample_images/"+name)
            for factor in [1,2]:
                large=cv2.resize(im,None,fx=factor,fy=factor,interpolation=cv2.INTER_CUBIC)
                p,method,score=suggest(large)
                self.assertGreater(score,.36);self.assertEqual(full_coordinates(p,large.shape).shape,(4,2))
if __name__=="__main__":unittest.main()
