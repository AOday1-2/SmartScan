"""Storage, preferences, and export quality regressions."""
import tempfile,unittest,os,io
from unittest.mock import patch
from pathlib import Path
from zipfile import ZipFile
from pypdf import PdfReader
from scanner.library import save_document,load_document,list_documents,delete_document,rename_document,save_preferences,load_preferences
from scanner.session import new_page,update_page,current
from ui.export_dialog import make_export

class LibraryTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.patch=patch.dict(os.environ,{"SMARTSCAN_DATA_DIR":self.tmp.name})
        self.patch.start();self.addCleanup(self.patch.stop);self.addCleanup(self.tmp.cleanup)
    def test_update_and_persistence(self):
        raw=Path("assets/sample_images/normal_01.jpg").read_bytes()
        a=new_page(raw,"original.jpg");b=new_page(raw,"second.jpg")
        for p in (a,b):p["settings"]["auto_orientation"]=False;update_page(p)
        doc_id=save_document("Initial",[a,b])
        doc,loaded=load_document(doc_id)
        self.assertEqual(loaded[0]["raw"],raw);self.assertEqual(loaded[0]["output"],a["output"])
        self.assertTrue(current(loaded[0]))
        loaded[0]["settings"]["brightness"]=20
        with self.assertRaises(ValueError):save_document("Changed",loaded,doc_id)
        self.assertEqual(list_documents()[0]["name"],"Initial")
        update_page(loaded[0]);loaded.reverse()
        self.assertEqual(save_document("Changed",loaded,doc_id),doc_id)
        updated,pages=load_document(doc_id)
        self.assertEqual(updated["created"],doc["created"])
        self.assertEqual([x["name"] for x in pages],["second.jpg","original.jpg"])
        self.assertEqual(len(list_documents()),1)
        for quality in ("High","Standard","Compressed"):
            out,_,_=make_export(pages,"PDF","Letter",quality)
            self.assertEqual(len(PdfReader(io.BytesIO(out)).pages),2)
        z,ext,_=make_export(pages,"ZIP","Auto","High")
        self.assertEqual(ext,"zip")
        self.assertEqual(ZipFile(io.BytesIO(z)).read("page_001.png"),pages[0]["output"])
        rename_document(doc_id,"Renamed");self.assertEqual(list_documents()[0]["name"],"Renamed")
        delete_document(doc_id);self.assertFalse(list_documents())
        with self.assertRaises(KeyError):load_document(doc_id)
    def test_preferences(self):
        save_preferences({"filter":"Black & White","quality":"High"});save_preferences({"quality":"Compressed"})
        self.assertEqual(load_preferences(),{"filter":"Black & White","quality":"Compressed"})

if __name__=="__main__":unittest.main()
