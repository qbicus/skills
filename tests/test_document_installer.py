"""Git lifecycle and isolated client wiring for shared document generation."""
from __future__ import annotations

import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock
import zipfile

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location("document_installer", ROOT / "installer/installer.py")
installer = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(installer)


@unittest.skipUnless(shutil.which("git"), "Git is required for lifecycle tests")
class DocumentInstallerTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name).resolve()
        self.remote = self.root / "source"
        self.remote.mkdir()
        self.git(self.remote, "init", "-q")
        self.git(self.remote, "config", "user.email", "test@example.invalid")
        self.git(self.remote, "config", "user.name", "Synthetic test")
        for name in (".gitignore", ".gitattributes"):
            shutil.copyfile(ROOT / name, self.remote / name)
        for name in ("skills/document-generation", "templates/document-generation"):
            shutil.copytree(ROOT / name, self.remote / name, ignore=shutil.ignore_patterns(
                "__pycache__", "private", "reference.pdf"))
        (self.remote / "README.md").write_text("baseline", encoding="utf-8")
        self.commit()
        self.checkout = self.root / "checkout"
        self.git(self.root, "clone", "-q", str(self.remote), str(self.checkout))
        self.private = {
            "templates/document-generation/private/example/style.json": b'{"fixture":true}',
            "templates/document-generation/private/example/assets/logo.png": b"fictional logo",
            "templates/document-generation/private/settings.json": b'{"defaults":{"incident":"private/example"}}',
            "templates/document-generation/reference.pdf": b"synthetic reference",
            "templates/executive-summary/reference.pdf": b"synthetic legacy reference",
            "cache/document-generation/example.json": b"cache",
            "cache/executive-summary/style-cache.json": b"legacy cache",
            "local/document-generation/venv/marker": b"optional environment",
        }
        for path, data in self.private.items():
            dest = self.checkout / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            dest.write_bytes(data)
        patch = mock.patch.object(installer, "FRAMEWORK_ROOT", self.checkout)
        patch.start()
        self.addCleanup(patch.stop)

    def git(self, cwd, *args):
        return subprocess.run(["git", *args], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()

    def commit(self):
        self.git(self.remote, "add", "-A")
        self.git(self.remote, "commit", "-qm", "Synthetic revision")

    def assert_private_unchanged(self):
        for path, data in self.private.items():
            self.assertEqual((self.checkout / path).read_bytes(), data, path)

    def test_fast_forward_preserves_private_data_and_public_archive(self):
        self.assertEqual(self.git(self.checkout, "status", "--porcelain"), "")
        (self.remote / "README.md").write_text("upgraded", encoding="utf-8")
        self.commit()
        installer.update_framework_from_git(True)
        self.assertEqual((self.checkout / "README.md").read_text(), "baseline")
        installer.update_framework_from_git(False)
        self.assertEqual((self.checkout / "README.md").read_text(), "upgraded")
        self.assert_private_unchanged()
        self.assertEqual(self.git(self.checkout, "status", "--porcelain"), "")
        archive = self.root / "public.zip"
        self.git(self.checkout, "archive", "--format=zip", "-o", str(archive), "HEAD")
        with zipfile.ZipFile(archive) as z:
            names = set(z.namelist())
            self.assertIn("skills/document-generation/SKILL.md", names)
            self.assertIn("templates/document-generation/standard/style.json", names)
            self.assertIn("templates/document-generation/corporate/style.json", names)
            for path in self.private:
                self.assertNotIn(path, names)

    def test_incoming_protected_path_blocks_update_even_without_local_collision(self):
        name = "templates/document-generation/private/another/style.json"
        path = self.remote / name
        path.parent.mkdir(parents=True)
        path.write_text("synthetic accidentally tracked data")
        self.git(self.remote, "add", "-f", name)
        self.commit()
        before = self.git(self.checkout, "rev-parse", "HEAD")
        with self.assertRaisesRegex(RuntimeError, "protected private document paths"):
            installer.update_framework_from_git(False)
        self.assertEqual(self.git(self.checkout, "rev-parse", "HEAD"), before)
        self.assert_private_unchanged()
        self.assertFalse((self.checkout / name).exists())
        # export-ignore is an additional archive defense, not a license to track it.
        archive = self.root / "export-defense.zip"
        self.git(self.remote, "archive", "--format=zip", "-o", str(archive), "HEAD")
        with zipfile.ZipFile(archive) as z:
            self.assertNotIn(name, z.namelist())

    def test_upstream_cannot_overwrite_other_ignored_operator_file(self):
        name = "local/document-generation/venv/marker"
        path = self.remote / name
        path.parent.mkdir(parents=True)
        path.write_text("upstream collision")
        self.git(self.remote, "add", "-f", name)
        self.commit()
        before = self.git(self.checkout, "rev-parse", "HEAD")
        with self.assertRaises(RuntimeError):
            installer.update_framework_from_git(False)
        self.assertEqual(self.git(self.checkout, "rev-parse", "HEAD"), before)
        self.assert_private_unchanged()

    def test_dirty_source_checkout_remains_untouched(self):
        (self.checkout / "README.md").write_text("local edits", encoding="utf-8")
        (self.remote / "README.md").write_text("upstream edits", encoding="utf-8")
        self.commit()
        installer.update_framework_from_git(False)
        self.assertEqual((self.checkout / "README.md").read_text(), "local edits")
        self.assert_private_unchanged()

    def test_registration_repair_and_unwire_leave_templates_alone(self):
        state = installer.default_state()
        homes = {f"{c.upper()}_HOME": str(self.root / c) for c in ("codex", "claude")}
        with mock.patch.dict(os.environ, homes), contextlib.redirect_stdout(io.StringIO()):
            for c in ("codex", "claude"):
                installer.wire_skills(c, state, False)
                installer.wire_skills(c, state, False)
                link = Path(homes[f"{c.upper()}_HOME"]) / "skills/document-generation"
                self.assertEqual(link.resolve(), (self.checkout / "skills/document-generation").resolve())
                self.assertEqual(state["managedSkills"][c].count("document-generation"), 1)
                installer.remove_managed_skills(c, state, False)
                self.assertFalse(link.exists())
        self.assert_private_unchanged()

    def test_optional_renderer_diagnostic_uses_venv_when_present(self):
        python = self.checkout / "local/document-generation/venv" / (
            "Scripts/python.exe" if os.name == "nt" else "bin/python")
        python.parent.mkdir(parents=True, exist_ok=True)
        python.touch()
        ok = subprocess.CompletedProcess([], 0, json.dumps({"dependencies":{"reportlab":True}}), "")
        with mock.patch.object(installer, "run", return_value=ok) as run:
            self.assertIn("dependency check OK", installer.document_renderer_status())
            self.assertEqual(run.call_args.args[0][0], str(python))
        absent = subprocess.CompletedProcess([], 0, json.dumps({"dependencies":{"reportlab":False}}), "")
        with mock.patch.object(installer, "run", return_value=absent):
            self.assertTrue(installer.document_renderer_status().startswith("optional; setup needed"))


if __name__ == "__main__":
    unittest.main()
