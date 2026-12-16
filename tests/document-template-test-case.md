# Tester case: document template foundation

Prerequisite: Python 3.11–3.14 and framework checkout. Run commands from the framework root.

1. Run `python -m unittest discover -s tests -p "test_*.py" -v`.
2. Run `python skills/document-generation/scripts/document_generation.py list-templates`. Expect standard and corporate; no private brand on a fresh checkout.
3. Resolve incident profile via `resolve-template --profile incident`; expect corporate. Executive-summary expects standard. Explicit `--template standard` overrides selection.
4. In a disposable directory (copy only public templates), run the CLI with `--templates-root PATH` before `install-template --archive PATH_TO_AUTHORIZED_PACK`. Expect a private template entry. Set incident default with `set-default --profile incident --template private/ID` using the returned ID. Verify subsequent resolution, and verify explicit corporate still works.
5. Modify a copied private asset; expect checksum error. Remove the configured private pack; expect error, not another brand. Reinstall only after explicit removal/back-up. Automated tests cover unsafe paths, symlink entries and duplicate/undeclared files.
6. Verify `git check-ignore templates/document-generation/private/settings.json` returns the path; public templates are not ignored. Do not copy private packs into a public release or force-add their files.

This checkpoint tests template management only, not PDF/DOCX rendering or client-specific web installation.

## Stage 5.2 rendering
1. Run doctor; install missing libraries into isolated environment as needed. Run full unit suite again, with no rendering tests skipped.
2. Run render using a synthetic JSON document and both formats with corporate template into an empty output folder. Inspect all PDF pages and render DOCX via LibreOffice/Word, inspect all pages. Confirm title, cards, table, charts/values, page numbers and labels. DOCX chart is an editable table.
3. Repeat with separately installed authorized private pack and verify logo, private palette, correct profile and generic explicit override.
4. Exercise long tables and paragraphs, bad schema, missing image, invalid cache, output overwrite refusal, Markdown limitation, reference cache hit and invalidation on modified source. No source text or fonts stored in cache. Review approximate extraction against reference before reporting branding fidelity.
5. Confirm no private output or cache is copied into the public package; keep project and global document cache ignored.
