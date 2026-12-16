# Executive summary PDF handoff (compatibility reference)

The shared [document-generation skill](../../document-generation/SKILL.md) owns all rendering and branding rules. This compatibility path remains for existing callers; do not implement a separate renderer here.

## Invocation

After the approved Markdown has been written and PDF is requested, run the shared CLI from the framework root, with the appropriate Python environment:

```text
python skills/document-generation/scripts/document_generation.py doctor
python skills/document-generation/scripts/document_generation.py render --input PATH_TO_EXECUTIVE_SUMMARY_MD --profile executive-summary --format pdf --project-root PROJECT_ROOT --framework-root FRAMEWORK_ROOT --output-dir FRESH_STAGING_DIRECTORY --basename executive-summary
```

If the source uses rich Markdown outside the documented subset, create a temporary JSON document-v1 model, check its content against Markdown, and pass that instead. The profile defaults to no cover, including when a corporate template is chosen, unless JSON explicitly requests one.

Use only one explicit `--template`, `--style` or `--reference` when requested. Otherwise reference lookup is legacy project `.ai/templates/executive-summary/reference.pdf`, legacy global `~/.ai/templates/executive-summary/reference.pdf`, shared project/global reference, configured profile default or the shared standard style. Explicit configurations that fail are not silently replaced by another brand. Cache migration, invalidation and font handling follow the shared skill. Reference-only derivation is approximate; for a company logo use an approved private template or explicit authorized style, not unverified legacy cached images. Legacy cache and reference files are never modified.

Review page renderings and content parity; then atomically move the staged PDF to the final executive-summary.pdf in the feature folder (same filesystem). For a requested regeneration retain the previous PDF until the replacement passes review, and do not replace symlinks or source/reference files. If regeneration fails, report the existing PDF as unchanged, not freshly generated.
