from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest
class UITest(unittest.TestCase):
    def test_batch_to_pdf_zip(self):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=120).run()
        self.assertFalse(app.exception)
        app.radio[1].set_value("Sample").run()
        self.assertFalse(app.exception)
        app.multiselect[0].set_value(app.multiselect[0].options[:2]).run()
        # AppTest selectbox data are formatted strings; use actual options via widget defaults if needed.
        next(b for b in app.button if b.label=="Add samples").click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["pages"]),2)
        next(b for b in app.button if b.label=="Process all pages").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(all(p["output"] for p in app.session_state["pages"]))
        app.radio[0].set_value("My Scans").run()
        self.assertFalse(app.exception)
        next(b for b in app.button if b.label=="Generate PDF").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state["pdf_bytes"][1].startswith(b"%PDF"))
        next(b for b in app.button if b.label=="Prepare PNG ZIP").click().run()
        self.assertTrue(app.session_state["zip_bytes"][1].startswith(b"PK"))
        app.radio[0].set_value("Experiments").run();self.assertFalse(app.exception)
if __name__=="__main__":unittest.main()
