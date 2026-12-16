"""Verify incident format contracts and real shared rendering with synthetic data."""
import hashlib
import json
from pathlib import Path
import shutil
import sys
import tempfile
from types import SimpleNamespace
import unittest

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/document-generation/scripts"))
from document_generation import DEFAULT_ROOT, set_default
from render_engine import doctor, render

READY=all(doctor()["dependencies"].values())


class IncidentHandoffContractTests(unittest.TestCase):
    def test_existing_investigation_and_delivery_boundaries(self):
        skill=(ROOT/"skills/investigate-website-incident/SKILL.md").read_text(encoding="utf-8")
        reporting=(ROOT/"skills/investigate-website-incident/references/reporting.md").read_text(encoding="utf-8")
        self.assertIn("dashboard navigation/screenshots",skill)
        self.assertIn("Ask whether DOCX versions are required (default: no)",skill)
        self.assertIn("Always deliver an incident-specific internal evidence ZIP",skill)
        self.assertIn("Preserve collected originals unchanged",skill)
        self.assertIn("document-generation",skill)
        self.assertIn("--profile incident",reporting)
        self.assertIn("--max-pdf-pages 1",reporting)
        self.assertIn("Action PDF is conditional and is always PDF-only",reporting)
        self.assertIn("SHA256SUMS",reporting)
        self.assertIn("hold ambiguous rows out",reporting)
        self.assertIn("never attach the full internal evidence archive",reporting.lower())
        for field in ("**To**","**Subject**","**Message**","**Attachments**"):
            self.assertIn(field,reporting)
        self.assertIn("without explicit authorization",reporting)


@unittest.skipUnless(READY,"Document generation dependencies not installed; run doctor")
class IncidentRenderTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.path=Path(self.temp.name).resolve()
        self.templates=self.path/"templates"
        for name in ("standard","corporate"):
            shutil.copytree(DEFAULT_ROOT/name,self.templates/name)

    def json_model(self,name,blocks,cover):
        p=self.path/(name+".json")
        p.write_text(json.dumps({"schemaVersion":1,"title":name.replace("-"," ").title(),
                                 "cover":cover,"classification":"Synthetic fixture","blocks":blocks}))
        return p

    def generate(self,name,blocks,cover,fmt="pdf",max_pages=None,folder="reports",template=None):
        p=self.json_model(name,blocks,cover)
        args=SimpleNamespace(input=p,output_dir=self.path/folder,format=fmt,basename=name,
             profile="incident",template=template,style=None,reference=None,project_root=None,
             framework_root=self.path/"framework",cache_dir=None,max_pdf_pages=max_pages)
        return render(args,self.templates)

    @staticmethod
    def findings():
        return [{"type":"heading","level":1,"text":"Observed impact"},
                {"type":"paragraph","text":"Fictional 5-minute availability interruption. Recovery confirmed by synthetic monitoring."},
                {"type":"callout","title":"Evidence limitation","text":"No historical audit data. Compromise not assessed.","variant":"warning"}]

    @staticmethod
    def actions():
        return [{"type":"heading","level":1,"text":"Proposed support escalation"},
                {"type":"paragraph","text":"To: support@example.invalid (fictional, unverified; do not send)"},
                {"type":"paragraph","text":"Subject: Synthetic incident review"},
                {"type":"paragraph","text":"Message: Please review the synthetic timestamps and confirm receipt."},
                {"type":"paragraph","text":"Attachments: sanitized-example.zip (fictional placeholder); do not attach internal evidence."},
                {"type":"paragraph","text":"Await operator approval and verified recipient."}]

    def test_default_public_reports_pdf_only_same_fingerprint(self):
        technical=self.generate("incident-report",self.findings(),True)
        executive=self.generate("executive-summary",self.findings(),False,max_pages=1)
        self.assertEqual(technical["template"],"corporate")
        self.assertEqual(executive["outputs"][0]["validation"]["pages"],1)
        self.assertEqual(technical["branding"]["styleSha256"],executive["branding"]["styleSha256"])
        self.assertEqual(sorted(p.name for p in (self.path/"reports").iterdir()),["executive-summary.pdf","incident-report.pdf"])

    def test_docx_opt_in_does_not_create_action_docx(self):
        technical=self.generate("incident-report",self.findings(),True,"both")
        executive=self.generate("executive-summary",self.findings(),False,"both",1)
        action=self.generate("post-incident-actions",self.actions(),False)
        self.assertEqual(len({x["branding"]["styleSha256"] for x in (technical,executive,action)}),1)
        self.assertEqual(sorted(p.name for p in (self.path/"reports").iterdir()),
                         ["executive-summary.docx","executive-summary.pdf","incident-report.docx","incident-report.pdf","post-incident-actions.pdf"])

    def test_private_default_consistency_and_explicit_public_override(self):
        # Synthetic private style; no real brand, logo or source document in public tests.
        private=self.templates/"private/example";private.mkdir(parents=True)
        s=json.loads((self.templates/"corporate/style.json").read_text(encoding="utf-8"))
        s.update(id="example",name="Fictional private profile",brandName="Fictional organization")
        style=private/"style.json";style.write_text(json.dumps(s))
        (private/"manifest.json").write_text(json.dumps({"schemaVersion":1,"id":"example","templateVersion":"1.0.0",
             "visibility":"private","files":{"style.json":hashlib.sha256(style.read_bytes()).hexdigest()}}))
        set_default(self.templates,"incident","private/example")
        tech=self.generate("incident-report",self.findings(),True)
        exe=self.generate("executive-summary",self.findings(),False,max_pages=1)
        self.assertEqual(tech["template"],"example")
        self.assertEqual(tech["branding"]["styleSha256"],exe["branding"]["styleSha256"])
        override=self.generate("alternate",self.findings(),False,template="corporate")
        self.assertNotEqual(tech["branding"]["styleSha256"],override["branding"]["styleSha256"])
        shutil.rmtree(private)
        with self.assertRaises((ValueError,OSError)):
            self.generate("missing-private",self.findings(),False)

    def test_page_limit_rejects_both_before_publication(self):
        blocks=self.findings()+[{"type":"pageBreak"},{"type":"paragraph","text":"Second page intentionally required."}]
        with self.assertRaisesRegex(ValueError,"page limit exceeded"):
            self.generate("executive-summary",blocks,False,"both",1)
        self.assertEqual(list((self.path/"reports").iterdir()),[])
        # A page limit is invalid when there is no PDF to verify.
        with self.assertRaisesRegex(ValueError,"requires PDF"):
            self.generate("invalid",self.findings(),False,"docx",1)


if __name__=="__main__":unittest.main()
