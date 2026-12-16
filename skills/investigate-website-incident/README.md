# Website Incident Wizard

Use for website downtime, monitoring alerts, IIS worker crashes, anomalous traffic,
Cloudflare evidence and suspected compromise. This is a standalone operational
investigation skill, not a feature implementation or automatic remediation workflow.

Examples:
- `Use $investigate-website-incident. I have Binary Canary DOWN and UP alerts.`
- `Use investigate-website-incident to continue this case from the attached logs.`
- `Use investigate-website-incident to reconcile IIS and Cloudflare evidence and produce reports.`

Codex and Claude use the framework's normal shared skill exposure mechanism.
In ChatGPT, select the existing personal skill with the same name.
Both versions use the same reporting workflow and support a local report-output
fallback where ChatGPT Library is not available. Keep both versions aligned. Keep credentials, raw incident logs and case outputs out of the
shared framework repository.

The Python 3 W3C analyzer is dependency-free. The operator runs any requested
PowerShell collectors on authorized Windows hosts; no live changes are automatic.

Final output: technical and executive PDF reports, optional DOCX versions (ask
first), a scoped internal incident evidence ZIP, and a separate post-incident
actions PDF if external follow-up is necessary. External evidence attachments
are sanitized separately; do not send them automatically.

Report formatting is delegated to the shared `document-generation` skill using the incident profile. The configured private default (if installed) or public generic corporate template is used consistently across reports. See references/reporting.md for the explicit PDF/DOCX choice, one-page limit and handoff. Evidence curation, ZIP integrity and external-action authorization remain the responsibility of this incident workflow.
