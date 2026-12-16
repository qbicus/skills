"""Enforce portable metadata without adding unsupported discovery-frontmatter fields."""

from pathlib import Path
import re
import unittest


ROOT = Path(__file__).resolve().parents[1]
FIELDS = ("Author", "Maintainer", "Project", "Version", "License")
STABLE_VERSION = re.compile(r"(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)\.(?:0|[1-9][0-9]*)")


class SkillMetadataTests(unittest.TestCase):
    def test_all_canonical_skills_have_portable_metadata(self):
        skills = sorted((ROOT / "skills").glob("*/SKILL.md"))
        self.assertTrue(skills, "No canonical skills found")
        for path in skills:
            with self.subTest(skill=path.parent.name):
                text = path.read_text(encoding="utf-8-sig")
                # Inspect the top-level YAML keys without introducing a YAML dependency.
                frontmatter = re.match(r"\A---\n(.*?)\n---\n", text, re.S)
                self.assertIsNotNone(frontmatter, "Missing discovery frontmatter")
                keys = re.findall(r"^([a-zA-Z][\w-]*):", frontmatter.group(1), re.M)
                self.assertCountEqual(keys, ["name", "description"])
                body = text[frontmatter.end():]
                self.assertEqual(len(re.findall(r"^## Skill information\s*$", body, re.M)), 1)
                metadata = re.match(
                    r"\A\s*# [^\n]+\n\s*## Skill information\n\s*((?:- [^\n]+\n)+)",
                    body,
                )
                self.assertIsNotNone(metadata, "Metadata must follow the main heading")
                entries = re.findall(r"^- ([^:\n]+): ([^\n]+)$", metadata.group(1), re.M)
                self.assertEqual(tuple(key for key, _ in entries), FIELDS)
                values = dict(entries)
                self.assertTrue(all(value.strip() for value in values.values()))
                self.assertEqual(values["Project"], "AI Framework")
                self.assertEqual(values["License"], "MIT")
                self.assertIsNotNone(STABLE_VERSION.fullmatch(values["Version"]))


if __name__ == "__main__":
    unittest.main()
