from pathlib import Path
import tempfile,os,unittest
from unittest.mock import patch
from streamlit.testing.v1 import AppTest
from scanner.library import list_documents,load_document,rename_document,delete_document,save_document
from scanner.session import current
from ui.export_dialog import make_export
from pypdf import PdfReader
from io import BytesIO
from zipfile import ZipFile

class UITest(unittest.TestCase):
    def test_scan_save_reopen_export(self):
        with tempfile.TemporaryDirectory() as data,patch.dict(os.environ,{"SMARTSCAN_DATA_DIR":data}):
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
            def check():self.assertFalse(app.exception,app.exception)
            def click(label):
                next(b for b in app.button if b.label==label).click().run();check()
            check()
            self.assertEqual(app.radio[0].options,["▣  Scanner","▤  My Documents","⚙  Settings"])
            app.multiselect[0].set_value(app.multiselect[0].options[:2]).run()
            click("Add samples")
            self.assertEqual(len(app.session_state["pages"]),2)
            click("Next: Enhance")
            click("Next: Review")
            self.assertTrue(all(current(p) for p in app.session_state["pages"]))
            click(":material/save: Save")
            docs=list_documents();self.assertEqual(len(docs),1)
            self.assertEqual(docs[0]["page_count"],2)
            doc,pages=load_document(docs[0]["id"])
            self.assertTrue(all(current(p) for p in pages))
            pdf,ext,_=make_export(pages,"PDF","A4","High")
            self.assertEqual(len(PdfReader(BytesIO(pdf)).pages),2)
            for fmt in ("JPG","PNG","ZIP"):
                result,ext,_=make_export(pages,fmt,"Auto","High")
                self.assertEqual(ext,"zip")
                self.assertEqual(len(ZipFile(BytesIO(result)).namelist()),2)
            rename_document(doc["id"],"Renamed")
            self.assertEqual(list_documents()[0]["name"],"Renamed")
            click("← All documents")
            self.assertTrue(any("Renamed" in str(x.value) for x in app.markdown))
            app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
            app.radio[0].set_value("My Documents").run();check()
            self.assertTrue(any("Renamed" in str(x.value) for x in app.markdown))
            app.radio[0].set_value("Settings").run();check()
            click("Save preferences")
            delete_document(doc["id"])
            self.assertEqual(list_documents(),[])

if __name__=="__main__":unittest.main()
