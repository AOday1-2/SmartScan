from pathlib import Path
import unittest
from streamlit.testing.v1 import AppTest
class UITest(unittest.TestCase):
    def test_sample_to_pdf(self):
        app=AppTest.from_file(str(Path(__file__).resolve().parents[1]/"app.py"),default_timeout=90).run()
        self.assertFalse(app.exception)
        app.radio[2].set_value("Sample").run()
        self.assertFalse(app.exception)
        add=next(b for b in app.button if b.label=="Add page to My Scans")
        add.click().run()
        self.assertFalse(app.exception)
        self.assertEqual(len(app.session_state["pages"]),1)
        app.radio[0].set_value("My Scans").run()
        self.assertFalse(app.exception)
        next(b for b in app.button if b.label=="Generate PDF").click().run()
        self.assertFalse(app.exception)
        self.assertTrue(app.session_state["pdf_bytes"][1].startswith(b"%PDF"))
        app.radio[0].set_value("Experiments").run()
        self.assertFalse(app.exception)
if __name__=="__main__":unittest.main()
