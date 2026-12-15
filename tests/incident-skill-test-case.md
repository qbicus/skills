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
