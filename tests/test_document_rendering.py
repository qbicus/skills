"""Rendering regression tests with synthetic input only; optional dependencies are explicit."""
import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from types import SimpleNamespace
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/document-generation/scripts"))
from document_generation import DEFAULT_ROOT,load_template
from render_engine import doctor

READY=all(doctor()["dependencies"].values())

@unittest.skipUnless(READY,"Document generation dependencies not installed; run doctor")
class DocumentRenderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.standard=load_template(DEFAULT_ROOT,"standard")["style"]

    def args(self,doc,**overrides):
        p=self.root/"source.json";p.write_text(json.dumps(doc),encoding="utf-8")
        args=dict(input=p,output_dir=self.root/"out",format="both",basename="report",profile="standalone",
                  template=None,style=None,reference=None,project_root=None,framework_root=None,cache_dir=None)
        return SimpleNamespace(**(args|overrides))

    def doc(self,blocks=None,**extra):
        return {"schemaVersion":1,"title":"Synthetic decision report","blocks":blocks or [{"type":"paragraph","text":"Fictional example with Romanian text: decizie, verificare."}],**extra}

    def test_v1_style_and_invalid_style(self):
        from input_model import validate_style
        legacy=json.loads((DEFAULT_ROOT/"standard/legacy-style-v1.json").read_text())
        result=validate_style(legacy,DEFAULT_ROOT/"standard",self.standard)
        self.assertEqual(result["typography"]["bodyPt"],legacy["typography"]["bodyPt"])
        invalid=json.loads(json.dumps(self.standard));invalid["page"]["marginsMm"]["left"]=-10
        with self.assertRaises(ValueError):validate_style(invalid,DEFAULT_ROOT/"standard",self.standard)

    def test_both_formats_and_overwrite_refused(self):
        from render_engine import render
        args=self.args(self.doc(),template="corporate")
        result=render(args,DEFAULT_ROOT)
        self.assertEqual(len(result["outputs"]),2)
        self.assertTrue(all(x["validation"]["structural"]=="passed" for x in result["outputs"]))
        with self.assertRaises(ValueError):render(args,DEFAULT_ROOT)

    def test_pdf_only_long_table_and_wrapping(self):
        from render_engine import render
        rows=[[f"Record {n:03}", "Long description with measured evidence and a clear outcome. "*3] for n in range(65)]
        doc=self.doc([{"type":"table","headers":["ID","Description"],"rows":rows}],cover=False)
        result=render(self.args(doc,format="pdf"),DEFAULT_ROOT)
        self.assertGreater(result["outputs"][0]["validation"]["pages"],1)
        self.assertFalse((self.root/"out/report.docx").exists())
        from pypdf import PdfReader
        pdf=PdfReader(self.root/"out/report.pdf")
        for page in pdf.pages:self.assertIn("Description",page.extract_text())

    def test_long_paragraph_crosses_pages_with_running_furniture(self):
        from render_engine import render
        content=" ".join(f"Observation {i} describes evidence in detail." for i in range(250))
        doc=self.doc([{"type":"paragraph","text":content}],cover=False,documentLabel="Example report",footerText="Synthetic data")
        result=render(self.args(doc,format="pdf",template="corporate"),DEFAULT_ROOT)
        self.assertGreater(result["outputs"][0]["validation"]["pages"],1)

    def test_reject_invalid_table_and_no_output(self):
        from render_engine import render
        doc=self.doc([{"type":"table","headers":["A","B"],"rows":[["A"]]}])
        with self.assertRaises(ValueError):render(self.args(doc),DEFAULT_ROOT)
        self.assertFalse((self.root/"out/report.pdf").exists())

    def test_reference_cache_hash_change_missing_and_no_source_text(self):
        from render_engine import render
        from reference_pdf import inspect_reference
        render(self.args(self.doc(),format="pdf"),DEFAULT_ROOT)
        src=self.root/"out/report.pdf";cache=self.root/"cache"
        first=inspect_reference(src,cache,self.standard)
        self.assertFalse(first["cacheHit"])
        self.assertTrue(inspect_reference(src,cache,self.standard)["cacheHit"])
        path=Path(first["cachePath"]);self.assertNotIn("Synthetic decision report",path.read_text())
        # Append valid trailing whitespace; bytes change without changing visible content.
        with src.open("ab") as f:f.write(b"\n")
        self.assertFalse(inspect_reference(src,cache,self.standard)["cacheHit"])
        src.unlink()
        with self.assertRaises(OSError):inspect_reference(src,cache,self.standard)

    def test_md_blocks_and_rejection(self):
        from input_model import load_document
        p=self.root/"test.md";p.write_text("# Title\n\n## Section\n\n- Item one\n- Item two\n\n| A | B |\n|---|---|\n| C | D |\n")
        doc=load_document(p);self.assertEqual([x["type"] for x in doc["blocks"]],["heading","list","table"])
        self.assertEqual(doc["blocks"][0]["level"],1)
        p.write_text("# Title\n\n```py\ncode\n```")
        with self.assertRaises(ValueError):load_document(p)

    def test_docx_only(self):
        from render_engine import render
        result=render(self.args(self.doc(),format="docx"),DEFAULT_ROOT)
        self.assertEqual(result["outputs"][0]["format"],"docx")
        self.assertFalse((self.root/"out/report.pdf").exists())

    def test_image_traversal_rejected(self):
        from render_engine import render
        doc=self.doc([{"type":"image","path":"../outside.png","caption":"Chart","alt":"Chart"}])
        with self.assertRaises(ValueError):render(self.args(doc),DEFAULT_ROOT)

if __name__=="__main__":unittest.main()
