# AI Framework Installer

**Status:** Windows x64 is live-validated for Codex and Claude Code. Linux x64 is live-validated for Codex; Linux Claude and Linux ARM64 validation remain pending.

Public bootstrap entry points:

- `install.ps1` — Windows interactive + non-interactive installer
- `install.sh` — Linux interactive bootstrap + non-interactive lifecycle entry point

Both use the shared `installer/installer.py` lifecycle core. The framework requires Git, Python **3.11-3.14**, and `uv`; bootstrap preflights these dependencies and installs missing prerequisites where supported. Fresh Windows bootstrap installs Python 3.14 when a compatible interpreter is not already present. Python, Git, and `uv` are never removed by framework uninstall.

## Lifecycle

```text
install
update-repair
change-profile
check-updates
uninstall
doctor
```

Fresh Windows bootstrap:

```powershell
& ([scriptblock]::Create((irm https://raw.githubusercontent.com/qbicus/skills/main/install.ps1)))
```

From an existing checkout/install, Windows with no arguments opens the interactive maintenance console:

```powershell
.\install.ps1
```

Menu:

```text
Install
Update / Repair
Change profiles
Check for updates
Uninstall
Doctor
Preview changes
Exit
```

Targets are `codex`, `claude`, or `both`. Profiles are `low`, `medium`, or `high`.

## Examples

Windows:

```powershell
.\install.ps1 install -Target codex -Profile low -Yes
.\install.ps1 update-repair -Target both -Yes
.\install.ps1 change-profile -Target codex -Profile medium -Yes
.\install.ps1 check-updates
.\install.ps1 doctor
```

Linux (x64 Codex live-validated):

```bash
./install.sh install --target codex --profile low --yes
./install.sh update-repair --target both --yes
./install.sh change-profile --target codex --profile medium --yes
./install.sh check-updates
./install.sh doctor
```

## Repository and versions

Canonical framework repository:

```text
https://github.com/qbicus/skills.git
```

`version.json` contains the framework version and bundled/expected AiIndex release tag. The installer compares the local framework version to the repository's `version.json`, and the installed AiIndex version to the latest GitHub release.

AiIndex release API:

```text
https://api.github.com/repos/qbicus/skills/releases/latest
```

Release downloads are checksum-verified with `SHA256SUMS`.

## Skill ownership

Framework skills keep their canonical names (`new-feature`, `debug`, `advisor`, etc.). The installer never prefixes skill names. Correct existing links/junctions are adopted; broken or wrong-target framework links are repaired; unrelated real directories are preserved and reported as conflicts.

Managed skill names are recorded per client in `~/.ai/local/installer-state.json` so uninstall removes only installer-managed framework links.

## Update / Repair

Update / Repair preserves the currently selected provider profile unless an explicit profile override is supplied. It repairs missing/broken installer-owned wiring and skips a healthy current AiIndex runtime.

The interactive Windows flow checks for available Framework/AiIndex updates and asks whether to include them in the repair.

The document-generation skill is discovered automatically. Install / Update / Repair registers it alongside all other canonical skills; Check for updates / Apply updates refreshes sources only, so follow it with Update / Repair for new registrations.

### Private templates and optional renderer

The framework doctor shows a non-blocking optional renderer status (dedicated environment if present, otherwise the framework interpreter). Set up dependencies using the isolated commands in the [skill README](../skills/document-generation/README.md); the installer never installs them globally.

Private templates, profile defaults, global reference PDFs and derived caches are operator-owned. They are kept in the framework root, ignored by Git, and untouched by normal update/repair or client uninstall. Updates fetch and validate the incoming tree before merging fast-forward only, refusing tracked protected document paths and overwrite of ignored files. A separate local clone does not copy ignored private packs; install them separately on each authorized machine. Do not use `git clean -fdx` or delete the framework directory without backing up operator-owned files.

For public source distribution, inspect the committed release tree and archive that revision with `git archive`, rather than zipping a live installed framework. Private packs are separate. Do not force-add private paths or publish source reference PDFs, caches, or incident evidence. Standalone skill packages must include only the reviewed skill source and public standard/corporate styles.

## Graphify

The Python package is `graphifyy`; the CLI is `graphify`.

An existing Graphify tool and existing client skill integration are preserved. The installer only installs the Graphify tool or client integration when missing.

When installing Graphify, `uv` is explicitly pinned to the framework's selected compatible Python interpreter. This avoids an automatic Python 3.15 selection causing `tree-sitter` to build from source on Windows.

## Shared state

Installer-owned state is recorded under:

```text
~/.ai/local/installer-state.json
```

Generated native provider wiring lives under `~/.ai/generated/` and is disposable/rebuildable.

The installer never owns or removes repository-local `.ai/providers/`, `.ai-index.json`, or `.ai-index/`.
