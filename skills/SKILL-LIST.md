# Skill List

22 canonical framework skills are available for installation in supported clients.

- `nf-spec` (used by `new-feature`)
- `nf-design` (used by `new-feature`)
- `nf-executive-summary` (used by `new-feature`)
- `nf-tasks` (used by `new-feature`)
- `nf-avalonia` (used by `new-feature`)
- `decision` (standalone, used by `new-feature`, `session-close`)
- `advisor` (standalone/manual, used by substantial workflows and repeated-failure checkpoints)
- `modernize-eval` (standalone)
- `modernize-plan` (standalone, used after `modernize-eval`)
- `parallel-exec` (standalone, used by `new-feature`, `modernize-plan`)
- `new-feature` (standalone)
- `session-close` (standalone)
- `code-review` (standalone)
- `debug` (standalone)
- `investigate-website-incident` (standalone)
- `document-generation` (standalone, shared formatting)
- `repo-init` (standalone; initializes/onboards repositories for framework use)
- `project-takeover` (standalone; invokes `repo-init`, then builds a targeted indexed understanding of an inherited project)
- `tas-01-project-architecture-analyzer` (standalone)
- `tas-02-architecture-project-grouper` (standalone)
- `tas-03-architecture-normalizer` (standalone)
- `tas-04-generator` (standalone)

## Short Explanations

### `new-feature`
Top-level gated workflow for building a feature from start to finish.
Chain: `nf-spec` -> approval -> `nf-design` -> approval -> `nf-executive-summary` -> optional PDF -> `nf-tasks` -> approval -> execution.
Also uses `decision` for important decisions and `nf-avalonia` when the feature includes Avalonia or cross-platform desktop UI.

### `nf-spec`
Specification stage for `new-feature`.
Creates the implementation-ready feature spec, including requirements, contracts, validation rules, phasing, explicit `substantial: true|false` classification, and parallel-execution preference.

### `nf-design`
Design stage for `new-feature`.
Turns the approved spec into a file-by-file implementation design with architecture, risks, observability, rollout, and test planning.


### `nf-executive-summary`
Stakeholder communication stage for `new-feature`.
Creates `executive-summary.md` from the approved spec/design, then asks whether a PDF is needed. Optional PDF rendering is delegated to `document-generation`, retaining explicit/project/global reference precedence and shared default resolution. The shared cache is SHA-256 and version checked.

### `nf-tasks`
Task-planning stage for `new-feature`.
Breaks the approved design into ordered tasks, assigns provider-neutral execution roles, marks sequential vs parallel-safe work, assigns agent slots when needed, applies the quality checklist, and keeps `dev-todos.md` usable as a live execution tracker.

### `nf-avalonia`
Support skill for Avalonia desktop UI work inside `new-feature`.
Adds Avalonia-specific guidance for spec, design, task planning, and execution without replacing the main approval chain.

### `advisor`
Independent checkpoint reviewer for substantial plans, repeated failures, and substantial completion checks. Supports `plan`, `stuck`, and `complete` modes and can also be invoked manually.

### `decision`
Standalone running decision log.
Records what was decided, why it was chosen, which alternatives were considered, and what was rejected so context survives across sessions.

### `modernize-eval`
Standalone modernization assessment workflow.
Evaluates an existing system and recommends targeted refactor, migration, phased replacement, or rewrite using a management-ready report plus three summary scores.

### `modernize-plan`
Standalone modernization planning workflow.
Takes an approved `modernize-eval` result and turns it into an execution-ready plan with current and target state, breaking changes, rollback, verification, and ordered modernization tasks.

The modernization READMEs include example prompts for the full flow: evaluation, approval, plan creation, and sequential or parallel execution.

### `parallel-exec`
Standalone parallel execution orchestrator.
Runs approved parallel-safe tasks from `dev-todos.md` or `modernize-plan.md` using worker assignments, live status tracking, and merge checkpoints.

All skill folders also include a `README.md` with short usage guidance and example prompts for teammates.

### `session-close`
Standalone end-of-session wrap-up.
Uses `decision` when needed, writes a short session summary, and records blockers, restart notes, next steps, and task status across one or more active features.

### `code-review`
Standalone review workflow.
Reviews code across correctness, security, architecture, observability, and tests, validates findings in context, fixes validated issues by default, and re-reviews until clean.

### `debug`
Standalone logs-first debugging workflow.
Reads production or build logs first, identifies the real failure pattern, narrows the root cause, and only then proposes or applies fixes.

### `investigate-website-incident`
Standalone interactive website incident wizard for monitoring alerts, IIS failures, traffic anomalies, CDN/WAF evidence, compromise checks and evidence-based reporting. Collects targeted read-only diagnostics in stages and preserves uncertainty; production changes require operator approval. Uses `document-generation` for technical and executive PDFs, optional DOCX and conditional post-incident-action PDF; evidence remains scoped by the incident workflow.

### `repo-init`
Standalone repository onboarding and repair workflow.
Inspects first, preserves existing project configuration, scaffolds missing framework files, configures AiIndex and Graphify repository intelligence as appropriate, maintains generated-data ignore rules, and verifies the resulting setup. When invoked by a parent workflow it returns a compact setup handoff and does not expand into general repository understanding.

### `project-takeover`
Standalone inherited-project onboarding workflow.
Performs a lightweight preflight, invokes `repo-init`, then uses AiIndex for semantic discovery, Graphify for structural verification, bounded delegated work, and targeted source reads to build a durable project understanding without exhaustively ingesting the repository into the primary context.

### `tas-01-project-architecture-analyzer`
Standalone repository architecture profiling workflow.
Scans one repository, writes a structured architecture profile under an external workspace folder, separates observed facts from inferred facts and unknowns, and keeps an append-only decisions log for assumptions and guessed integrations.

### `tas-02-architecture-project-grouper`
Standalone architecture workspace grouping workflow.
Reads multiple analyzer outputs from `01-analyzer`, groups related projects into platforms only when evidence is strong enough, identifies shared services and cross-project dependencies, and writes grouped outputs plus an append-only decisions log under `02-grouper`.

### `tas-03-architecture-normalizer`
Standalone architecture normalization workflow.
Reads analyzer and grouper outputs, resolves canonical names for projects, services, datastores, integrations, and platforms, preserves original aliases, flags uncertain matches for manual review, and writes deterministic normalized outputs plus an append-only decisions log under `03-normalizer`.

### `tas-04-generator`
Standalone Technical Architecture Specification generation workflow.
Reads normalized architecture data, creates missing TAS templates when needed, writes a master TAS plus one TAS file per platform and optional project TAS files, and records assumptions or missing context under `04-tas`.

### `document-generation`
Shared PDF/DOCX formatting and template discovery for standard, generic corporate and separately installed private styles. Used by `nf-executive-summary` and `investigate-website-incident`; can also be invoked directly.
