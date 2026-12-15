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
- In ChatGPT, select the existing personal skill with the same name and repeat
  the first interaction; the local framework version must not replace it.
