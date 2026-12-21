# AI Framework Changelog

All notable changes to the AI Framework are recorded here. Framework versions and AiIndex runtime versions are tracked separately in `version.json`.

Historical entries were reconstructed from the supplied first-parent Git commit history and changes to `version.json`. Historical dates are the dates of the commits that set the framework version, not independently verified release-tag or publication dates. New entries use the release preparation date; publication and final commit are recorded separately if verified. Earlier implementation commits are grouped under the next version that records them; where the history only supplies a short commit subject, the description is intentionally conservative.

## [Unreleased]

No changes recorded yet.

## [0.7.0] - 2026-12-21

Release preparation; Windows and installed-client acceptance pending. Not yet published.

### Added

- `document-generation` v1.1.0 introduces optional, manifest-validated private editorial styles with A4 portrait flow and landscape layouts, approved bundled TrueType fonts and artwork, strict font identity and glyph coverage checks, and searchable subset CID TrueType PDF output.
- Added optional structured creative, analytical and cross-team reporting blocks: statement and closing pages, cards, status and comparison tables, summary rows, sliders, dial, Venn, positioning map, process flow, timeline, categorical charts, captioned tables, approved cover artwork, moodboard, quote, keyword and people-document modes.
- Added editable DOCX equivalents for editorial components, with native text, images and tables. Charts and diagrams use editable data tables, not fixed vector pages. Confidential people-document markings and image-crop privacy are preserved; classifications are not access control.
- Added private template aliases, protected font and licence assets, fontTools dependency checks, and documentation for separate private-pack upgrade and rollback.

### Compatibility

- Built-in standard/corporate styles, existing non-editorial private styles, reference-PDF discovery/cache precedence, format opt-in, staged verification and one-page limits remain supported. Existing public and legacy renderer behavior is unchanged.
- PDF remains the default workflow format; DOCX is opt-in. Word output references approved fonts without embedding them, and editable pagination and appearance can vary. Editorial components require explicit source values and approved artwork; overflowing dedicated blocks fail visibly instead of truncating content.
- Private branding and assets remain outside public Git and source archives. Private client distributions are separate from the canonical public framework; no company-specific template or private settings are included.
- 22 canonical skills; only document-generation changes to 1.1.0. `nf-executive-summary` and `investigate-website-incident` remain 1.1.0; the other 19 remain 1.0.0. AiIndex remains `aiindex-2026.09.22`.

### Validation

- 122 automated tests passed on an isolated Linux candidate; previous/public and legacy PDF raster/text and DOCX content checked against the prior release. Multi-page pagination, one-page limit, scoped synthetic incident reporting and private pack integrity exercised. Native Windows, installed-client and Microsoft Word acceptance remain pending at preparation. Final verified repository commit and publication will be recorded separately.

## [0.6.0] - 2026-12-15

### Added

- Centralized framework changelog with reconstructed release history, AUTHORS.md and portable author, maintainer, project, version and license metadata for canonical skills.
- Added `document-generation` v1.0.0, the 22nd canonical skill. It provides shared PDF and editable DOCX generation from a validated document schema or bounded Markdown, with structural verification, staged output and optional PDF page limits.
- Added public standard and generic corporate templates, a schema-v2 style contract, and template discovery, installation, validation and profile defaults. Authorized private packs are distributed separately and stored locally within the framework; no private artwork or reference PDFs are shipped in the public repository.
- Added versioned, hash-checked visual reference extraction/cache, dependency diagnostics, isolated renderer setup guidance, Windows registered static TrueType lookup, and automated template, renderer, installer and delivery regression coverage.

### Changed

- `nf-executive-summary` v1.1.0 delegates optional PDF generation to the shared skill, preserving mandatory Markdown, approval gates, reference precedence and staged regeneration.
- `investigate-website-incident` v1.1.0 delegates technical/executive PDFs, requested DOCX and conditional post-incident action PDFs to the shared skill. Retains the investigation, scoped evidence ZIP, external attachment and authorization contracts.
- Framework documentation, help, installer and skill catalogue describe shared rendering and private template ownership. Doctor reports optional renderer readiness without installing dependencies.
- Framework Git updates check the fetched revision for protected document paths, require a fast-forward merge and refuse overwriting ignored files. Public source archives exclude private templates, local references and derived caches.

### Fixed

- A failed Git update now surfaces as a failure rather than continuing as though the update succeeded.
- A missing configured template fails visibly, and a one-page incident executive PDF must pass its page limit before publication.
- Corrected cross-platform test fixtures after Windows/Python 3.13 acceptance exposed UTF-8, CRLF/LF, Windows junction, native AiIndex filename and PATH dry-run assumptions. No renderer or investigation runtime change was required.

### Validation and compatibility

- 74 automated tests passed during isolated Linux candidate verification; actual Windows/Office and installed-client conversation acceptance remain manual checks. Reference-derived styles are approximate; DOCX chart data and cover layout differ from PDF. Evidence curation is agent-led, not a universal automated sanitizer.
- Other 19 existing canonical skills remain at v1.0.0. AiIndex remains `aiindex-2026.09.22`. Web skill updates are a separate step, not included in this local framework release.
- Release preparation date: 2026-12-15; final repository commit and publication not yet verified.

## [0.5.0] - 2026-12-15

### Added

- Required incident-specific internal evidence archives containing relevant logs, monitoring evidence, diagnostics, reports, an evidence manifest and SHA-256 checksums.
- Conditional post-incident action PDF containing external follow-up instructions, ready-to-use messages, verified destinations and attachment requirements.

### Changed

- Website incident investigations generate technical and executive PDF reports by default; DOCX versions are optional and requested explicitly.
- Incident evidence packaging filters working copies to the affected website, relevant investigation windows and justified corroborating evidence, preserving originals and recording exclusions.
- External evidence attachments are sanitized separately from the internal archive; external actions require operator authorization.

**Version commit:** `3c42f0e`

## [0.4.0] - 2026-12-15

### Added

- Added `investigate-website-incident` as the 21st canonical framework skill.
- Introduced interactive investigation of website outages, IIS/Windows application pool failures, traffic anomalies, Cloudflare evidence and suspected compromise.
- Added read-only collection guidance, W3C log analysis, evidence reconciliation, remediation and incident reporting guidance.
- Registered the skill in framework instructions, documentation and catalog, with regression coverage for log analysis and Codex/Claude skill wiring.

**Implementation:** `86add18`. **Version commit:** `1d2ad2b`.

## [0.3.0] - 2026-11-26

### Added

- Added `nf-executive-summary` as the 20th canonical framework skill.
- Introduced stakeholder-facing Markdown summaries between design approval and task decomposition, with optional branded PDF output.
- Added explicit, project and global PDF branding references, a portable bundled standard style, and SHA-256-based style-cache invalidation.

### Changed

- Updated new-feature orchestration, repo-init guidance, documentation and catalogs.
- Preserved approved specification and design as the source for task decomposition rather than the executive summary.

**Version commit:** `13edca9`.

## [0.2.2] - 2026-10-20

### Added

- Added Windows and Linux prerequisite preflight summaries, Python compatibility reporting in Doctor, and regression tests for fresh-machine onboarding.

### Changed

- Defined the supported framework Python range as 3.11–3.14 and preferred Python 3.14 for fresh Windows installs.
- Improved Graphify compatibility diagnostics and failure reporting.
- Documented supported prerequisites and bootstrap behavior.

**Version commit:** `d103477`.

## [0.2.1] - 2026-10-18

### Added

- Licensed the framework under MIT.
- Added sqlite-vec third-party attribution and MIT license notices.
- Documented bundled sqlite-vec archives and native binaries, and public license guidance.

### Fixed

- Corrected Linux installer preview documentation.

**Version commit:** `7081366`.

## [0.2.0] - 2026-10-17

### Added

- Added `project-takeover` as the 19th canonical skill for inherited-project onboarding and targeted repository understanding.
- Added repo-init handoff before takeover, and guidance for bounded delegation using AiIndex, Graphify and targeted source reads.
- Finalized Windows Codex and Claude installer lifecycle support.
- Added interactive Linux installer and finalized Linux Codex lifecycle support.

### Changed

- Updated project onboarding, team guidance, framework catalog, prompts, help and installer documentation to reflect validated capabilities.

### Fixed

- Fixed Linux installer execution and permission issues.

**Implementation commits:** `0b96e91`, `f303e57`, `ba92ae2`, `c8689fa`, `0f85800`, `ce85e23`, `8ca4e53`. **Version commit:** `47d84d5`.

## [0.1.0] - 2026-10-04

### Added

- Introduced provider-aware AI execution roles, advisor checkpoints, native Codex subagents and runtime fallback support.
- Added usage profiles and finalized Codex role routing, fallbacks and advisor validation.
- Added cross-platform framework installation, lifecycle management and diagnostics, followed by installer script iterations.
- Introduced `version.json` with framework version 0.1.0 and AiIndex runtime version `aiindex-2026.09.22`.

**Implementation commits:** `e1c6c17`, `d554499`, `01df0a3`, `402d4f8`, `7dfe559`, `4d1c0fe`. **Version commit:** `53e6a52`.

## Pre-version history

- **2026-09-22:** Shared AI framework updates (`8d102d8`, `a0d4ba5`).
- **2026-04-09:** Initial repository commits (`9d3b19a`, `fcf2c6b`).

No framework version was recorded in the supplied history before 0.1.0. The supplied short subjects do not establish the details of these earlier changes.

## Changelog maintenance

- Record notable user-facing changes under `Unreleased` as work progresses.
- Group changes by category (Added, Changed, Fixed, Removed, Security, Deprecated) where applicable.
- When preparing a release, review the entries, move them under the confirmed version/date and update `version.json`; start a fresh `Unreleased` section.
- Record any independently updated AiIndex runtime or skill version only when it actually changes. Do not silently bump them with the framework.
