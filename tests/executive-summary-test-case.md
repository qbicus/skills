# Tester case: shared rendering for executive summary

Use a disposable feature folder with approved fictional spec/design.

1. Invoke nf-executive-summary. Confirm Markdown appears at _localnotes/<feature>/executive-summary.md before PDF preference is requested. Decline PDF. Confirm no PDF or DOCX generated and workflow returns to nf-tasks. This is a manual agent interaction test.
2. Repeat with explicit PDF preference. Confirm no redundant question, shared CLI invoked with --profile executive-summary --format pdf, Markdown unchanged, PDF exists at the canonical path only after structural and visual validation. No DOCX.
3. Put distinct synthetic references in project and global legacy paths; verify project wins, explicit requested reference/template wins over both, removing project uses global reference and global shared cache. Remove global to exercise shared project reference/default. A missing explicit reference errors instead of silently falling back.
4. For a previously requested PDF, change approved upstream content and regenerate from the newly written Markdown. Confirm prior PDF remains until the new staged PDF passes review. Simulate invalid source/reference or failed rendering; prior PDF remains unchanged and blocker is reported. Then successfully regenerate and confirm PDF matches the new Markdown. Do not overwrite any reference or source file.
5. Check legacy no-logo cache migration and source/hash checks; old cache remains untouched. Confirm standard fallback has no cover, and explicit corporate template defaults to compact executive-summary unless user explicitly requests cover in JSON.
6. Run unit suite. Automated tests exercise the shared CLI, not an actual Codex/Claude conversation. Test interaction (decline, reuse preference and parent return) manually at the integration stage.
