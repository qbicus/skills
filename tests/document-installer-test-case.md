# Tester case: shared document skill installer and private ownership

Use a disposable framework checkout and isolated Codex/Claude client homes; do not test destructive operations on a real installation. Never use real private logos or evidence in public tests.

1. Install / Update / Repair for each client. Confirm `document-generation` is a canonical link/junction resolving into the framework, appears once, and Doctor reports all 22 canonical links healthy. Repair a second time; links and provider profile remain intact.
2. Install an authorized test template using the document CLI and set its incident default. Record hashes for every installed template file and settings, plus any local reference PDFs and caches. Record the optional environment location.
3. Preview and run a normal fast-forward update in the disposable checkout. Hashes must be unchanged, and the CLI must still resolve the configured template. Confirm `git status --porcelain` excludes operator-owned paths. A dirty tracked file must block automatic Git updates.
4. In a disposable upstream repository only, deliberately force-add fictional data under a protected path. Update must fail before merge, with HEAD and private files unchanged. Remove the test revision from any shared publication process. Similarly, an upstream collision with another ignored file must not overwrite it.
5. Inspect a public source ZIP made with `git archive` from the reviewed committed revision. It must include canonical skill source and both public templates, and exclude private packs/settings, all local references/caches and renderer environment. The Git index must not track protected data even if export-ignore could hide it in an archive. Test fixtures never leave the disposable repo.
6. Confirm Framework Doctor reports the optional renderer setup status without installing anything. On a clean client without rendering dependencies, install/repair/other skills remain usable. Set up the dedicated environment per the README, use its interpreter, and rerun Doctor and a sample render.
7. Uninstall selected clients; confirm shared private files and environment remain. Reinstall / Update / Repair and check the same template resolves. Restart clients as needed if skill discovery is cached.

Automated coverage: `tests/test_document_installer.py` (real isolated Git and link operations; mocked dependency probe). Manual Windows/PowerShell and live client verification remains required. Automated tests use synthetic fixtures; full installed-pack rendering and complete end-to-end incident testing are separate checks.

Release verification on Windows: install approved static TrueType regular/bold faces, run the renderer with the dedicated interpreter, verify reported font names/substitutions and inspect both PDF and Word/LibreOffice-rendered DOCX. Windows registry matching is covered by synthetic tests; real registry and Office behavior require the target machine.
