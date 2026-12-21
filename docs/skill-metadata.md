# Canonical skill metadata and versioning

Canonical framework skills are distributed through Codex, Claude Code and, where
applicable, ChatGPT Web. Preserve the same attribution and version when copying
a canonical skill between clients.

## Required metadata

Keep the existing YAML discovery frontmatter restricted to `name` and
`description`. Immediately after the main Markdown heading in `SKILL.md`, use
this human-readable section:

```markdown
## Skill information

- Author: Virgil Cristea
- Maintainer: Virgil Cristea
- Project: AI Framework
- Version: 1.0.0
- License: MIT
```

Record actual author and maintainer attribution. Preserve existing contributors
and applicable license notices. Do not invent dates or infer exclusive ownership
from attribution. The repository-level author list and license are
[`AUTHORS.md`](../AUTHORS.md) and [`LICENSE`](../LICENSE).

The 21 existing skills use `1.0.0` as their formal versioning baseline. In
framework 0.6.0, the two workflows integrated with shared document generation
(`nf-executive-summary` and `investigate-website-incident`) advance to `1.1.0`;
the remaining 19 and new `document-generation` skill are at `1.0.0`. This is a
versioning baseline, not a claim that earlier versions did not exist.

Framework 0.7.0 advances only `document-generation` to 1.1.0. The remaining
canonical skills retain their 0.6.0 versions. Independently maintained private
client editions can have their own versions when their packaged resources and
behavior differ; record the canonical renderer version and edition version in
their metadata. Private edition assets and distribution records are not part of
the public repository.

## Version changes

Skill versions are independent of framework versions in `version.json` and
document-template schema versions.

| Change to a skill | Version action | Example |
|---|---|---|
| Correction or bug fix that preserves the workflow contract | Patch | 1.0.0 to 1.0.1 |
| New backward-compatible capability | Minor | 1.0.0 to 1.1.0 |
| Breaking workflow, output or invocation contract | Major | 1.0.0 to 2.0.0 |
| No change to a skill | Keep its version | 1.0.0 stays 1.0.0 |

Use standard stable numeric versions (MAJOR.MINOR.PATCH). Decide version changes
during review, update the metadata alongside the affected workflow, and record
notable changes in [CHANGELOG.md](../CHANGELOG.md). Do not bump all skills merely
because the framework version changes. New canonical skills start at 1.0.0.
When distributing a skill to another client, keep its version aligned with its
actual canonical content; document any genuinely different client behavior.

## Validation

Run `python -m unittest discover -s tests -p "test_*.py" -v` from the framework
root. Metadata validation automatically covers every canonical skill discovered
under `skills/`, including newly added skills.
