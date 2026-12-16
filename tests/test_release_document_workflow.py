"""Release-candidate exercises; only synthetic evidence and installed-font fixtures."""
from pathlib import Path
import tempfile
import unittest
import sys

from incident_workflow_fixture import exercise

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"skills/document-generation/scripts"))
from render_engine import doctor

READY=all(doctor()["dependencies"].values())

@unittest.skipUnless(READY, "Rendering requirements not installed")
class ReleaseWorkflowTests(unittest.TestCase):
    def test_scoped_incident_delivery(self):
        with tempfile.TemporaryDirectory() as temp:
            result=exercise(Path(temp)/"case")
            self.assertTrue(result["originals_unchanged"])
            self.assertEqual(result["origin"]["retained"],7)
            self.assertEqual(result["edge_retained"],4)
            self.assertEqual(result["provider_records"],3)
            self.assertEqual(result["reports"][1]["outputs"][0]["validation"]["pages"],1)
            self.assertNotIn("reports/incident-report.docx",result["archive_members"])
            self.assertNotIn("EXAMPLE-056-provider-evidence.zip",result["archive_members"])

    def test_windows_registered_static_faces(self):
        from fonts import registered_windows_font
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp).resolve()
            for name in ("regular.ttf","bold.ttf","other.ttf","variable.otf"):
                (root/name).touch()
            entries=[("Example Family Display (TrueType)","other.ttf"),
                     ("Example Family Regular (TrueType)","regular.ttf"),
                     ("Example Family Bold (TrueType)",str(root/"bold.ttf")),
                     ("Example Family Italic (TrueType)","other.ttf"),
                     ("Other family Regular (OpenType)","variable.otf")]
            self.assertEqual(registered_windows_font(entries,[root],"Example Family"),root/"regular.ttf")
            self.assertEqual(registered_windows_font(entries,[root],"Example Family",True),root/"bold.ttf")
            self.assertIsNone(registered_windows_font(entries,[root],"Example"))
            self.assertIsNone(registered_windows_font(entries,[root],"Other family"))
            self.assertIsNone(registered_windows_font(entries[:2],[root],"Example Family",True))

if __name__=="__main__":unittest.main()
