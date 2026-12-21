"""Public/private template discovery, configuration and archive-safety regression tests."""
import hashlib
import json
from pathlib import Path
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "skills/document-generation/scripts"
sys.path.insert(0, str(SCRIPT))
import document_generation as dg


class TemplateTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name).resolve() / "templates"
        self.root.mkdir()
        for name in dg.PUBLIC:
            shutil.copytree(dg.DEFAULT_ROOT / name, self.root / name)

    def pack(self, extra=None, bad_hash=False, name="example", assets=None):
        style = json.loads((self.root / "corporate/style.json").read_text())
        style["id"] = name
        style["logo"] = {"enabled": True, "asset": "assets/logo.png"}
        files = {"style.json": json.dumps(style).encode(), "assets/logo.png": b"synthetic fixture"}
        files.update(assets or {})
        hashes = {p: hashlib.sha256(b).hexdigest() for p,b in files.items()}
        if bad_hash:
            hashes["assets/logo.png"] = "0"*64
        manifest = {"schemaVersion": 1, "id": name, "templateVersion": "1.0.0",
                    "visibility": "private", "files": hashes}
        archive = Path(self.temp.name) / "pack.zip"
        with zipfile.ZipFile(archive, "w") as z:
            for path, data in files.items():
                z.writestr(f"{name}/{path}", data)
            z.writestr(f"{name}/manifest.json", json.dumps(manifest))
            if extra:
                z.writestr(*extra)
        return archive

    def test_public_defaults_and_catalog(self):
        self.assertEqual(dg.resolve_template(self.root, "incident")["id"], "corporate")
        for profile in ("standalone", "executive-summary"):
            self.assertEqual(dg.resolve_template(self.root, profile)["id"], "standard")
        self.assertEqual([x["id"] for x in dg.list_templates(self.root)], list(dg.PUBLIC))
        self.assertEqual(dg.resolve_template(self.root, "incident", "standard")["source"], "explicit")

    def test_private_default_and_explicit_override(self):
        self.assertEqual(dg.install_template(self.root, self.pack())["id"], "private/example")
        self.assertEqual(dg.resolve_template(self.root, "incident")["id"], "corporate")
        selected = dg.set_default(self.root, "incident", "private/example")
        self.assertEqual(selected["source"], "configured")
        self.assertEqual(dg.resolve_template(self.root, "incident")["id"], "private/example")
        self.assertEqual(dg.resolve_template(self.root, "standalone")["id"], "standard")
        self.assertEqual(dg.resolve_template(self.root, "incident", "corporate")["id"], "corporate")

    def test_missing_configured_pack_never_silently_falls_back(self):
        dg.install_template(self.root, self.pack())
        dg.set_default(self.root, "incident", "private/example")
        shutil.rmtree(self.root / "private/example")
        with self.assertRaises(dg.TemplateError):
            dg.resolve_template(self.root, "incident")
        self.assertEqual(dg.resolve_template(self.root, "incident", "corporate")["id"], "corporate")

    def test_checksum_mismatch_no_partial_install(self):
        with self.assertRaises(dg.TemplateError):
            dg.install_template(self.root, self.pack(bad_hash=True))
        self.assertFalse((self.root / "private/example").exists())

    def test_modified_installed_asset_rejected(self):
        dg.install_template(self.root, self.pack())
        (self.root / "private/example/assets/logo.png").write_bytes(b"changed")
        with self.assertRaises(dg.TemplateError):
            dg.load_template(self.root, "private/example")
        self.assertIn("error", dg.list_templates(self.root)[-1])

    def test_pack_refuses_existing_install(self):
        archive = self.pack()
        dg.install_template(self.root, archive)
        with self.assertRaises(dg.TemplateError):
            dg.install_template(self.root, archive)
        self.assertEqual(dg.load_template(self.root, "private/example")["version"], "1.0.0")

    def test_traversal_and_undeclared_files_rejected(self):
        for path in ("example/../../outside", "example/assets/extra.png", "example/assets/CON.png",
                     "example/assets/back\\slash.png", "example/assets/LOGO.PNG"):
            with self.subTest(path=path):
                with self.assertRaises(dg.TemplateError):
                    dg.install_template(self.root, self.pack(extra=(path, b"unsafe")))
                self.assertFalse((self.root / "private/example").exists())

    def test_symlink_entry_rejected(self):
        link = zipfile.ZipInfo("example/assets/link.png")
        link.create_system = 3
        link.external_attr = (stat.S_IFLNK | 0o777) << 16
        with self.assertRaises(dg.TemplateError):
            dg.install_template(self.root, self.pack(extra=(link, b"outside")))

    def test_bad_configuration_explicit_selection_still_works(self):
        private = self.root / "private"
        private.mkdir()
        (private / "settings.json").write_text('{"schemaVersion":1,"defaults":{"incident":"../bad"}}')
        with self.assertRaises(dg.TemplateError):
            dg.resolve_template(self.root, "incident")
        self.assertEqual(dg.resolve_template(self.root, "incident", "corporate")["source"], "explicit")

    def test_declared_font_assets_and_notices_are_integrity_checked(self):
        # The installer verifies bytes and paths; the renderer will validate
        # the actual TrueType face when it is selected for rendering.
        font = "assets/fonts/Example-Regular.ttf"
        archive = self.pack(assets={font: b"synthetic font bytes",
                                   "assets/fonts/LICENSE.txt": b"synthetic licence"})
        dg.install_template(self.root, archive)
        self.assertEqual((self.root / "private/example" / font).read_bytes(), b"synthetic font bytes")
        (self.root / "private/example" / font).write_bytes(b"tampered")
        with self.assertRaises(dg.TemplateError):
            dg.load_template(self.root, "private/example")

    def test_font_assets_reject_unapproved_locations_and_types(self):
        for path in ("assets/Example.ttf", "assets/fonts/Example.otf",
                     "assets/fonts/script.py", "assets/fonts/nested/Example.ttf"):
            with self.subTest(path=path):
                with self.assertRaises(dg.TemplateError):
                    dg.install_template(self.root, self.pack(assets={path: b"unsafe"}))
                self.assertFalse((self.root / "private/example").exists())

    def test_private_alias_preserves_existing_template_and_defaults(self):
        dg.install_template(self.root, self.pack())
        settings = self.root / "private/settings.json"
        settings.write_text(json.dumps({"schemaVersion": 1, "defaults": {},
                                       "aliases": {"private/example-legacy": "private/example"}}))
        selected = dg.resolve_template(self.root, "standalone", "private/example-legacy")
        self.assertEqual(selected["id"], "private/example")
        self.assertEqual(selected["alias"], "private/example-legacy")
        self.assertEqual(dg.set_default(self.root, "incident", "private/example-legacy")["id"], "private/example")
        saved = json.loads(settings.read_text())
        self.assertEqual(saved["aliases"], {"private/example-legacy": "private/example"})
        self.assertEqual(saved["defaults"]["incident"], "private/example")
        self.assertIn("private/example-legacy", [x.get("alias") for x in dg.list_templates(self.root)])
        # Explicit canonical selection works independently of alias settings.
        self.assertEqual(dg.resolve_template(self.root, "incident", "private/example")["id"], "private/example")

    def test_invalid_missing_and_chained_aliases_never_fall_back(self):
        dg.install_template(self.root, self.pack())
        settings = self.root / "private/settings.json"
        for aliases in ({"private/alias": "corporate"}, {"standard": "private/example"},
                        {"private/alias": "private/alias"},
                        {"private/alias": "private/other", "private/other": "private/example"},
                        {"private/alias": "private/missing"}):
            with self.subTest(aliases=aliases):
                settings.write_text(json.dumps({"schemaVersion": 1, "defaults": {"incident": "private/alias"},
                                                "aliases": aliases}))
                with self.assertRaises(dg.TemplateError):
                    dg.resolve_template(self.root, "incident")
                self.assertEqual(dg.resolve_template(self.root, "incident", "private/example")["id"], "private/example")

    def test_alias_cannot_shadow_existing_physical_template(self):
        dg.install_template(self.root, self.pack())
        dg.install_template(self.root, self.pack(name="other"))
        settings = self.root / "private/settings.json"
        settings.write_text(json.dumps({"schemaVersion": 1, "defaults": {},
                                       "aliases": {"private/example": "private/other"}}))
        self.assertEqual(dg.load_template(self.root, "private/example")["id"], "private/example")
        (self.root / "private/example/assets/logo.png").write_bytes(b"tampered")
        with self.assertRaises(dg.TemplateError):
            dg.load_template(self.root, "private/example")

    def test_legacy_style_is_unmodified(self):
        # Git may normalize CRLF/LF independently for existing and newly added
        # files. Require exact bytes apart from that transport-level difference.
        legacy = (self.root / "standard/legacy-style-v1.json").read_bytes()
        original = (ROOT / "skills/nf-executive-summary/assets/standard-style.json").read_bytes()
        self.assertEqual(legacy.replace(b"\r\n", b"\n"), original.replace(b"\r\n", b"\n"))

    @unittest.skipUnless(shutil.which("git"), "Git not available")
    def test_private_ignored_public_not_ignored(self):
        # Test in a synthetic Git repository, including when source came from an archive.
        subprocess.run(["git", "init", "-q", str(self.root)], check=True)
        shutil.copyfile(ROOT / ".gitignore", self.root / ".gitignore")
        for filename, expected in (("templates/document-generation/private/example/style.json", 0),
                                   ("templates/document-generation/private/settings.json", 0),
                                   ("templates/document-generation/corporate/style.json", 1)):
            check = subprocess.run(["git", "-C", str(self.root), "check-ignore", "-q", filename])
            self.assertEqual(check.returncode, expected)


if __name__ == "__main__":
    unittest.main()
