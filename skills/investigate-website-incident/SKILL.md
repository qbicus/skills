---
name: investigate-website-incident
description: Interactive incident-response wizard for website downtime, HTTP errors, IIS/Windows Server application pool crashes, high traffic, suspected attacks and compromise checks. Start from Binary Canary or other monitoring alerts, operator observations, or existing evidence; gather targeted read-only PowerShell diagnostics and Cloudflare analytics, investigate iteratively, produce technical report and executive summary with uncertainty and remediation. Use when asked to investigate or document a website outage, incident, possible exploit, or repeated IIS worker failure.
---

# Website incident wizard

## Skill information

- Author: Virgil Cristea
- Maintainer: Virgil Cristea
- Project: AI Framework
- Version: 1.1.0
- License: MIT


Guide the operator through a case, not a generic checklist. Ask only missing questions in small batches; wait for results at each evidence gate. Accept pasted output or files/ZIPs and resume from the current stage. Never assume every outage is an attack. Work only on systems the operator is authorized to administer.

## Start and maintain case state

1. Ask first: “Do you have the monitoring DOWN and UP/recovery emails (Binary Canary or equivalent)? Upload or paste whichever you have.” If already present, extract details rather than asking again. If no alerts, ask affected URL/host, server/environment, hosting stack, observed symptom/status, outage start/end with timezone or approximate range, current status and restoration action. If UP missing, distinguish ongoing, operator-confirmed recovered, and monitor-confirmed recovered. Ask server/IIS/site/pool identifiers only when unknown. Ask whether other sites/hosts are affected, recent maintenance/deploy/recycle, authorized scans/load, and any known security changes as these become relevant. Do not invent details.
2. Maintain a case ledger in conversation, optionally a private saved case checkpoint: scope/authorization, timestamps in UTC and original offset, sources and provenance, established facts, hypotheses/confidence, gaps, scripts issued/results, containment and decisions, next action. Do not store credentials. Summarize progress at each gate; use existing case evidence instead of restarting.
3. If outage ongoing, prioritize safe restoration and evidence preservation: capture pool state/process IDs/current logs if feasible without delaying restoration. Ask the operator before any restart, policy change, block or other production mutation; never perform changes automatically. If evidence indicates active compromise, recommend incident escalation/containment, preserving evidence and avoiding destructive remediation; do not casually declare safe.

## Stage A — Initial outage diagnostics

For IIS/Windows read [Windows collection](references/windows.md). Tailor a compact PowerShell script to known host/site, UTC window (default 30 min before and after first alert; extend when appropriate), paths and Windows version. Use read-only collection and write reports/ZIP in a fresh local folder; explain how to run as Administrator and upload, not paste huge logs. Discover site/pool/log locations when unknown. Capture WAS, relevant Application/System events, pool failure/recycle/process settings and site identification. Preserve exact timestamps/PIDs, event record IDs and XML fields where useful. Read output, determine trigger/mechanism, then choose next collector rather than requesting every log at once.

For other stacks ask stack-specific logs, system/service status, reverse proxy and process telemetry for bounded timeframe; don't apply IIS commands to Linux. Distinguish origin, proxy, DNS/TLS, application, resource, and dependency failures.

## Stage B — Branch by findings

- Repeated recycling, WAS 5002/5013/5011/5009/5010/5117 or crash: request 7–14 day history, crash WER metadata and event 1000/1001/.NET 1026; correlate process ID (hex/decimal), application identity, timestamps and signature. Recycles are not crashes; compare configured limits, don't assume all failures visible or infer faulty module from name. If no dump, record native cause unresolved; propose bounded capture separately with user approval, storage and sensitive-data protections.
- Traffic spike, many 4xx/5xx, suspicious path/query or crawler indicators: request IIS W3C logs around incident and a baseline (prior comparable period); HTTPERR logs for failures not reaching IIS. Use [traffic analysis](references/traffic.md) and bundled scripts/analyze_w3c.py. Correlate actual field names, request timestamps, slow endpoints, bot signatures and source IP. Avoid equating scan probes with exploitation.
- Other pool/site failures: search relevant WAS history or matching log indicators across affected hosts and compare signatures, baseline and maintenance windows. If a distinct cause exists, separate it from the immediate outage.
- No clear cause: widen time range, ask for application/SQL/dependency/provider logs and monitoring metrics; state uncertainty and don't over-collect.

## Stage C — Edge/CDN evidence

Ask whether Cloudflare is in front of this site, if relevant. If yes, offer two routes: read-only API collection with local environment-variable token (preferred for repeatability), or exact dashboard navigation/screenshots and JSON/CSV exports per [Cloudflare collection](references/cloudflare.md). Do not ask for API secrets in chat. Verify current official documentation and zone plan/dataset permissions before generating scripts or navigation. Correlate UTC windows, source IP, hosts, edge/origin statuses, Ray IDs, rule actions, sampling and export limits. Do not add edge blocks to origin counts as if a complete population. If not Cloudflare, adapt to actual CDN/WAF or skip with reason.

## Stage D — Reconcile and evaluate compromise

Ask operator whether any identified scans were authorized. Establish scope across relevant sites/hosts, when and how containment/recovery occurred; no unsupported attribution. Perform targeted post-incident checks per Windows collection guide, including audit coverage, historical process execution, persistence, malware/Defender, log clearing, changed web files, application/database logs and current/historical network visibility. For suspected successful exploitation, recommend escalation and deeper forensics; do not rely solely on absence of logs, signature matches or timestamp checks. If audit disabled/retention insufficient, mark not assessable. Never promise that a server was not breached.

Present findings with confirmed / strongly supported / possible / not assessed labels. Explain likely trigger, failure mechanism, root cause if established, client impact, confirmed restoration, data/access impact (not established unless proven), evidence limitations, and outstanding steps. Verify chronology and counts with actual data (min/max timestamp, not first/last rows); explain differences between alert time, event time and reported duration. Separate authorized remediation and recommendations from completed actions.

## Stage E — Finish and deliver

Once sufficient evidence is gathered or the operator asks to conclude, read [reporting](references/reporting.md). Ask whether DOCX versions are required (default: no); do not ask again if the operator has already decided. Always prepare a technical incident report and one-page executive summary as PDFs, plus DOCX versions only if requested. Include the remediation/action list, evidence register, source references and outstanding limitations.

Always deliver an incident-specific internal evidence ZIP alongside the final reports. Preserve collected originals unchanged; filter working copies to the affected website, relevant incident/baseline windows and any justified cross-site or historical evidence. Include collected relevant logs, monitoring evidence, diagnostic scripts and outputs, final reports and a filtering/checksum manifest. Exclude unrelated items and secrets. Verify the archive contents, counts and integrity before delivery.

If follow-up outside the investigation is required, produce a separate `post-incident-actions.pdf` with actionable instructions, verified destination/contact, ready-to-use messages or ticket/form text, exact safe attachments, approvals and follow-up steps for each action. Generate a separate, sanitized external evidence attachment when needed; never attach the whole internal archive to an external message by default. Do not send, submit, block or otherwise perform external actions without explicit operator authorization.

Delegate report formatting and validation to the shared `document-generation` skill using profile `incident` and the format/cover/page-limit handoff in [reporting](references/reporting.md). Use one verified branding selection for the complete case. The incident skill owns evidence, findings, report content, ZIP filtering and external-action decisions; the generator only formats approved content and never receives unrestricted raw logs or sends actions. Keep the executive summary to one PDF page and the action document PDF-only. Save to ChatGPT Library when available, otherwise use an operator-approved, access-restricted local output directory outside tracked source files. Render/validate reports and verify chronology/counts before packaging. Provide links or exact local paths for every deliverable. Report any unavailable format or validation capability and remaining gaps rather than delaying reports indefinitely; label preliminary when appropriate.

At every step, if new evidence changes earlier assumptions, explicitly update the ledger and conclusions. End with the next specific question or script, not all remaining tasks at once.
