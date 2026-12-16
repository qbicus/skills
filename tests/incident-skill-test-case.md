# Tester-facing test case: website incident skill

- Preconditions: the updated framework is installed; select the relevant client
  (Codex or Claude). Use a synthetic monitoring alert and synthetic logs, never
  production credentials or real incident evidence for this test.
- Run the framework skill catalog command and verify the incident skill appears.
- Run the installer Doctor after local Update / Repair and verify the new skill
  is linked to the canonical framework folder. Do not select unrelated updates.
- In the client, request: "Use investigate-website-incident. I have a monitoring
  DOWN alert for a website." Verify the workflow first asks for the monitoring
  alerts or missing details, then requests bounded, read-only diagnostics.
- Provide synthetic IIS records out of timestamp order, then synthetic CDN
  records. Verify the workflow distinguishes edge and origin observations, does
  not claim proven compromise from scans, and does not change production systems.
- Ask for final reports. Verify output destination and confidentiality, the
  technical report and executive summary, timeline, counts and limitations.
- Answer no to the DOCX question; verify both PDFs exist and no DOCX is created.
  Repeat with yes and verify matching DOCX versions are provided.
- Supply a synthetic shared HTTP log with two hostnames, relevant and irrelevant
  time windows, a sample secret field, and a separate cross-site corroborating
  event. Verify the internal ZIP excludes unrelated rows and secrets, retains
  justified cross-site evidence, preserves source originals, includes reports
  and a manifest with counts and SHA-256 hashes, and passes integrity checks.
  If hostname/site is unknown, verify ambiguous rows are withheld and explained.
- Simulate an abuse-provider escalation using fictional contact data marked as
  unverified. Verify a separate post-incident-actions.pdf lists destination,
  subject, full message, exact sanitized attachment filenames, approvals and
  follow-up. Verify the internal evidence ZIP is not proposed as the external
  attachment, and no contact or external action occurs automatically.
- Repeat with no external follow-up; verify the action PDF is omitted and the
  absence of external actions is explicitly reported.
- In ChatGPT, select the existing personal skill with the same name and repeat
  the first interaction; the local framework version must not replace it.

## Stage 5.4 shared document rendering

- Verify shared incident profile is used for technical, executive and conditional action report, and all report fingerprints agree. Public default is corporate; configure an authorized private template and repeat. Remove the configured private pack; verify a visible failure rather than silent public fallback, then explicitly select corporate if desired.
- Executive summary and action report have no cover; technical report can use branded cover. Verify one-page PDF executive summary. Force two pages with a synthetic page break and test `--max-pdf-pages 1`: no PDF or DOCX from the failed combined render may be published. Verify DOCX page count separately.
- Test PDF-only and PDF+DOCX choices. Verify the action report is always PDF-only even when main DOCX reports are requested. No action report when no justified follow-up.
- Check every rendered report against the case ledger, including time offsets, counts, confidence, missing audit data, remediation status and exact sanitized attachment filenames. Reject staging JSON, cache, unverified drafts and unrelated raw logs from the final evidence ZIP.
- Run the automated suite. It exercises actual renderer paths and instruction contracts with synthetic data; evidence filtering, ZIP creation and client conversation gates require an end-to-end operator-led test, not just static assertions.

## Release-candidate synthetic end-to-end walkthrough

Run `python tests/incident_workflow_fixture.py PATH_TO_NEW_PRIVATE_TEST_DIRECTORY` with renderer dependencies installed. The fixture emulates the operator/agent curation step for its deliberately known W3C/edge schemas; it is **not** a production sanitizer. It creates a fictional mixed-site shared log, edge export, scoped screenshot and monitoring evidence, preserves originals, generates three PDFs, and verifies a curated internal ZIP and a distinct provider attachment. Expected: 7/12 origin rows retained, 4/6 edge rows retained, 3 provider-specific records; no unrequested DOCX. With `--format both`, two main DOCX files are generated but not an action DOCX. Use `--templates-root PATH` for an isolated installed private default; documents must use consistent branding. Validate the executive PDF is one page and visually inspect every file. No real actions or contacts.

On a supported client, additionally invoke the skill conversationally using the fixture's original evidence, report the exact framework revision, verify its questions/approval gates, compare its independently curated files with the fixture's expected counts, and check its actual ZIP, action draft and private branding. Repeat with explicit PDF-only choice and DOCX opt-in. The fixture is a deterministic walkthrough, not a proof of live Codex/Claude conversation behavior.
