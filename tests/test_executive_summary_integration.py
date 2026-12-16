"""Integration boundaries of the Markdown-first executive-summary PDF handoff."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT=Path(__file__).resolve().parents[1]
SCRIPT=ROOT/"skills/document-generation/scripts/document_generation.py"
sys.path.insert(0,str(SCRIPT.parent))
from render_engine import doctor

READY=all(doctor()["dependencies"].values())


class ExecutiveSummaryContractTests(unittest.TestCase):
    def test_skill_preserves_markdown_gate_and_delegates(self):
        skill=(ROOT/"skills/nf-executive-summary/SKILL.md").read_text()
        self.assertIn("Markdown artifact is mandatory",skill)
        self.assertIn("If the user declines, return control",skill)
        self.assertIn("Do not invoke the generator if PDF is declined",skill)
        self.assertIn("executive-summary` profile",skill)
        self.assertIn("PDF only",skill)
        self.assertIn("preserve it until the new PDF has passed",skill)
        self.assertIn("document-generation",skill)
        self.assertNotIn("6. Reference-PDF analysis and cache",skill)


@unittest.skipUnless(READY,"Document generation dependencies not installed; run doctor")
class ExecutiveSummaryPDFTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name).resolve()
        self.project=self.root/"project";self.framework=self.root/"framework"
        self.template_root=self.framework/"templates/document-generation"
        for name in ("standard","corporate"):
            shutil.copytree(ROOT/"templates/document-generation"/name,self.template_root/name)
        self.feature=self.project/"_localnotes/example";self.feature.mkdir(parents=True)
        self.md=self.feature/"executive-summary.md"
        self.md.write_text("# Customer import\n\n## Executive Overview\n\nFictional example with no committed dates.\n\n## Scope\n\n- Review the importer.\n- Keep existing validation.\n",encoding="utf-8")
        self.project_ref=self.project/".ai/templates/executive-summary/reference.pdf"
        self.global_ref=self.framework/"templates/executive-summary/reference.pdf"

    def reference(self,path,label):
        from reportlab.pdfgen.canvas import Canvas
        from reportlab.lib.pagesizes import A4
        path.parent.mkdir(parents=True,exist_ok=True)
        c=Canvas(str(path),pagesize=A4)
        c.setFont("Helvetica",11);c.drawString(55,700,label);c.save()
        return path.read_bytes()

    def render(self,label,extra=(),expected=0,input_path=None):
        stage=self.feature/label
        args=[sys.executable,str(SCRIPT),"--templates-root",str(self.template_root),"render",
              "--input",str(input_path or self.md),"--profile","executive-summary","--format","pdf",
              "--project-root",str(self.project),"--framework-root",str(self.framework),
              "--output-dir",str(stage),"--basename","executive-summary",*extra]
        proc=subprocess.run(args,capture_output=True,text=True)
        self.assertEqual(proc.returncode,expected,proc.stderr)
        return json.loads(proc.stdout) if expected==0 else proc.stderr

    def test_markdown_first_standard_pdf_only(self):
        prior=self.md.read_bytes()
        result=self.render("fresh")
        self.assertEqual(result["template"],"standard")
        self.assertEqual(len(result["outputs"]),1)
        self.assertEqual(result["outputs"][0]["validation"]["pages"],1)
        self.assertEqual(self.md.read_bytes(),prior)
        self.assertFalse((self.feature/"fresh/executive-summary.docx").exists())
        self.assertFalse((self.feature/"executive-summary.pdf").exists())

    def test_legacy_project_then_global_cache_scope_and_explicit_selection(self):
        project_bytes=self.reference(self.project_ref,"Project visual reference")
        global_bytes=self.reference(self.global_ref,"Global visual reference")
        explicit=self.root/"explicit.pdf";self.reference(explicit,"Explicit visual reference")
        shared=self.project/".ai/templates/document-generation/reference.pdf"
        self.reference(shared,"Shared visual reference")
        result=self.render("project")
        self.assertEqual(result["branding"]["referencePath"],str(self.project_ref))
        self.assertTrue(Path(result["branding"]["cachePath"]).is_relative_to(self.project/".ai/cache/document-generation"))
        self.assertEqual(self.project_ref.read_bytes(),project_bytes)
        result=self.render("explicit",("--reference",str(explicit)))
        self.assertEqual(result["branding"]["referencePath"],str(explicit))
        result=self.render("named",("--template","corporate"))
        self.assertEqual(result["template"],"corporate")
        self.assertEqual(result["outputs"][0]["validation"]["pages"],1)  # compact profile overrides default cover
        self.project_ref.unlink()
        result=self.render("global")
        self.assertEqual(result["branding"]["referencePath"],str(self.global_ref))
        self.assertTrue(Path(result["branding"]["cachePath"]).is_relative_to(self.framework/"cache/document-generation"))
        self.assertEqual(self.global_ref.read_bytes(),global_bytes)
        self.assertEqual(self.render("global-again")["source"],"reference-cache")
        self.global_ref.unlink()
        self.assertEqual(self.render("shared")["branding"]["referencePath"],str(shared))

    def test_verified_legacy_cache_migration_preserves_old_cache(self):
        source=self.reference(self.project_ref,"Visual data")
        style=json.loads((self.template_root/"standard/legacy-style-v1.json").read_text())
        legacy=self.project/".ai/cache/executive-summary/style-cache.json"
        legacy.parent.mkdir(parents=True)
        legacy.write_text(json.dumps({"schemaVersion":1,"sourcePdf":str(self.project_ref),
            "sourceSha256":hashlib.sha256(source).hexdigest(),"style":style}))
        before=legacy.read_bytes()
        result=self.render("migration")
        self.assertEqual(result["template"],"legacy")
        self.assertEqual(legacy.read_bytes(),before)
        self.assertTrue(Path(result["branding"]["cachePath"]).is_file())

    def test_regeneration_staging_preserves_previous_pdf_on_failure(self):
        initial=self.render("first")
        destination=self.feature/"executive-summary.pdf"
        Path(initial["outputs"][0]["path"]).replace(destination)
        previous=destination.read_bytes()
        self.md.write_text("# Customer import\n\nFictional updated scope.\n",encoding="utf-8")
        broken=self.root/"missing.pdf"
        self.render("failed",("--reference",str(broken)),expected=2)
        self.assertEqual(destination.read_bytes(),previous)
        result=self.render("next")
        # Caller promotes only after its visual gate; simulate the final atomic move.
        new=Path(result["outputs"][0]["path"])
        self.assertEqual(destination.read_bytes(),previous)
        new.replace(destination)
        self.assertNotEqual(destination.read_bytes(),previous)
        self.assertTrue(self.md.is_file())


if __name__=="__main__":unittest.main()
