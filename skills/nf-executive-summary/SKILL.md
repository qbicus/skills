---
name: nf-executive-summary
description: "Create a stakeholder-facing executive summary from an approved new-feature spec and design before task decomposition. Always write the Markdown summary, then ask whether a PDF is needed. When PDF is requested, delegate formatting and validation to document-generation, retaining explicit/project/global visual reference overrides and standard fallback."
---

# NF Executive Summary

## Skill information

- Author: Virgil Cristea
- Maintainer: Virgil Cristea
- Project: AI Framework
- Version: 1.1.0
- License: MIT


Create a concise, management-ready summary from the approved feature artifacts. This skill sits after design approval and before `nf-tasks` in the `new-feature` workflow.

The Markdown artifact is mandatory. PDF is optional and must be explicitly offered after the Markdown file is created.

## Audience

Write primarily for:

- project managers;
- product owners;
- delivery stakeholders;
- non-implementation technical stakeholders;
- leadership that needs scope, impact, risk, and rollout context without a file-by-file engineering plan.

## Source of truth

Use the approved artifacts as authoritative inputs:

- `<projectFolder>/_localnotes/<featureShortName>/specs.md`;
- `<projectFolder>/_localnotes/<featureShortName>/design.md`;
- `<projectFolder>/_localnotes/<featureShortName>/decisions.md` when relevant.

Do not introduce new scope, requirements, architecture decisions, dates, commitments, or estimates that are not supported by those sources. Clearly label unresolved items.

`executive-summary.md` is a communication artifact, not an implementation source of truth. `nf-tasks` must continue to derive task decomposition from the approved design/spec, not from this summary.

## Workflow

1. Confirm inputs
- Require an approved design and its approved spec.
- Capture `projectFolder` and `featureShortName`.
- Read relevant material decisions when they materially affect scope, risk, rollout, dependencies, or stakeholder expectations.
- If approval status is unclear, do not present a final executive summary as approved-state documentation.

2. Draft the stakeholder summary
- Translate technical language into concise stakeholder-facing language.
- Preserve exact product/business behavior, constraints, risks, dependencies, and rollout implications from the approved artifacts.
- Avoid task IDs, file-by-file implementation details, class names, low-level storage details, and internal mechanics unless they materially affect scope, risk, delivery, compliance, operations, or stakeholder expectations.
- Scale depth to the feature: small/local changes may be approximately half a page; substantial features may need several pages.

3. Write Markdown
- Default output: `<projectFolder>/_localnotes/<featureShortName>/executive-summary.md`.
- Markdown is always the primary artifact and must be created even when PDF is requested.
- Do not add an approval gate for the executive summary unless the user explicitly requests one.

4. Ask about PDF
- After the Markdown file has been written, ask whether a PDF version is needed unless the invoking parent workflow already has an explicit PDF preference for this feature.
- Reuse a known prior preference when regenerating after an upstream change: regenerate the PDF automatically if it was previously requested; do not repeatedly ask if it was previously declined unless the user changes that preference.
- If the user declines, return control to the parent workflow so `nf-tasks` can continue.
- If the user accepts, generate `<projectFolder>/_localnotes/<featureShortName>/executive-summary.pdf` from the same summary content. Do not independently rewrite the content for PDF.

5. Delegate optional PDF to the shared `document-generation` skill
- Do not invoke the generator if PDF is declined; no separate DOCX offer or output is part of this workflow. The parent feature workflow continues normally.
- Locate the canonical `document-generation` skill alongside this skill in the framework. Read its SKILL.md and input contract; the shared skill owns template resolution, reference analysis/cache, fonts, rendering and verification. Do not copy its renderer or branding rules into this skill.
- Use the exact Markdown summary already written as source. For supported Markdown, pass the file directly; for richer Markdown, prepare a temporary validated JSON model preserving headings, paragraphs, lists, table values, links as text/URLs and all substantive content in the same order. Check parity with Markdown before rendering. Do not re-author, shorten or invent content. If conversion cannot preserve content, retain Markdown and report the PDF blocker.
- Use the `executive-summary` profile, pass the actual project root and framework root, and request **PDF only**. Default to no cover; a user-approved JSON cover override is permitted. Explicit template/style/reference selection is supplied only when requested. Existing reference paths retain priority over shared defaults; see [PDF handoff](references/pdf-style-rules.md).
- Run the shared dependency doctor. If dependencies are missing, report the exact blocker and isolated-environment installation guidance. No automatic global installs or silent fallback to ad hoc formatting.
- Pass a fresh staging directory inside the feature folder and the basename `executive-summary`. Inspect the generated PDF using the shared skill and compare it to the Markdown; structural success alone is not visual approval.
- After verification, move the staged PDF to the required final path. If regenerating a previously requested PDF, replacing that prior PDF is authorized by the existing affirmative preference, but preserve it until the new PDF has passed structural and visual checks; never overwrite a symlink, reference or source document. Use an atomic replacement on the same filesystem. If any check fails, keep the previous PDF unchanged and report that it was not regenerated. Clean up only the staging files created for this invocation.
- Report the Markdown and PDF paths, selected template/reference and any font substitutions or verification limitations. Return control to the parent workflow without introducing a new approval gate.

## Required Markdown Sections

Use these sections in this order unless the user explicitly requests a different stakeholder format:

1. Executive Overview
2. Why We Are Doing This
3. What Will Change
4. User / Business Impact
5. In Scope
6. Out of Scope
7. Delivery Approach
8. Dependencies and Assumptions
9. Risks and Mitigations
10. Testing and Acceptance
11. Rollout / Operational Impact
12. Open Decisions or Questions

Omit empty boilerplate. When a section genuinely has nothing material to report, use a short `None identified` / `Not applicable` statement rather than inventing content.

## Output Convention

Primary:

```text
<projectFolder>/_localnotes/<featureShortName>/executive-summary.md
```

Optional PDF:

```text
<projectFolder>/_localnotes/<featureShortName>/executive-summary.pdf
```

Project branding override:

```text
<repo>/.ai/templates/executive-summary/reference.pdf
```

Global branding override:

```text
~/.ai/templates/executive-summary/reference.pdf
```

Derived branding and cache are now owned by `document-generation`. Legacy reference paths above remain valid. Valid legacy no-logo caches are eligible for migration; the old files are not changed. The new shared cache is scoped to the reference's project/global location under `.ai/cache/document-generation/`. Standard fallback comes from `templates/document-generation/standard/style.json` in the framework root.

## Quality Gate

Before returning the Markdown artifact, verify:

- content is traceable to the approved spec/design/decisions;
- no new requirements or commitments were invented;
- scope and out-of-scope statements match approved artifacts;
- risks/dependencies/rollout implications are understandable without implementation-level context;
- unresolved decisions are clearly called out;
- low-level technical detail is included only when stakeholder-relevant;
- the Markdown file exists at the reported path;
- the user is asked whether a PDF is needed unless an explicit or previously recorded preference already resolves it.

Before returning a PDF, additionally verify:

- the shared skill was invoked with profile executive-summary and PDF only;
- branding precedence was resolved correctly;
- a reference PDF, when used, was treated only as a visual source;
- cache validity was checked using SHA-256 plus cache schema version;
- no embedded font binary was extracted/reused;
- generated PDF was rendered and visually checked;
- PDF content matches the Markdown source;
- existing outputs were not replaced before the new PDF passed verification.
