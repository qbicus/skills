# Tester-facing test case: canonical skill metadata

- Run `python -m unittest discover -s tests -p "test_skill_metadata.py" -v`.
- Verify that all canonical skills have one Skill information section after
  their main heading, with author, maintainer, project, version and license.
- Verify that the installer still discovers the same existing skill names;
  name and description remain the only discovery frontmatter fields.
- Confirm that attribution and the individual version remain visible in copied
  skill files. Confirm the repository license and contributor notices are intact.
- Compare the original workflow instructions against the updated skills; this
  metadata-only baseline change must not alter their execution logic.
