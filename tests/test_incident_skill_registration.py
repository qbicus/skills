"""Verify the canonical incident skill is discoverable and linkable by both clients."""
import contextlib
import importlib.util
import io
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
NAME = "investigate-website-incident"
SPEC = importlib.util.spec_from_file_location("incident_installer", ROOT / "installer/installer.py")
INSTALLER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(INSTALLER)


class IncidentSkillRegistrationTests(unittest.TestCase):
    def test_catalog_matches_discovery(self):
        names = {path.name for path in INSTALLER.list_skills()}
        self.assertIn(NAME, names)
        catalog = (ROOT / "skills/SKILL-LIST.md").read_text(encoding="utf-8")
        self.assertIn(f"{len(names)} canonical framework skills", catalog)
        self.assertIn(f"- `{NAME}` (standalone)", catalog)

    def test_both_clients_wire_canonical_skill(self):
        # Isolate all client directories: no user's installed skills or config is touched.
        with tempfile.TemporaryDirectory() as tmp:
            homes = {client: Path(tmp) / client for client in ("codex", "claude")}
            environment = {f"{client.upper()}_HOME": str(home) for client, home in homes.items()}
            state = INSTALLER.default_state()
            with mock.patch.dict(os.environ, environment), contextlib.redirect_stdout(io.StringIO()):
                for client, home in homes.items():
                    INSTALLER.wire_skills(client, state, False)
                    link = home / "skills" / NAME
                    self.assertEqual(link.resolve(), (ROOT / "skills" / NAME).resolve())
                    self.assertIn(NAME, state["managedSkills"][client])
                    healthy, expected, issues = INSTALLER.skill_health(client, state)
                    self.assertEqual(healthy, expected)
                    self.assertEqual(issues, [])


if __name__ == "__main__":
    unittest.main()
