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
The framework version adds a local report-output fallback; otherwise keep both
versions aligned. Keep credentials, raw incident logs and case outputs out of the
shared framework repository.

The Python 3 W3C analyzer is dependency-free. The operator runs any requested
PowerShell collectors on authorized Windows hosts; no live changes are automatic.
