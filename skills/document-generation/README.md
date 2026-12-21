# Document Generation

Shared document formatting. See [SKILL.md](SKILL.md) and [template contract](references/templates.md).

Run from the framework root (Python 3.11+):

```sh
python skills/document-generation/scripts/document_generation.py list-templates
python skills/document-generation/scripts/document_generation.py resolve-template --profile incident
python skills/document-generation/scripts/document_generation.py install-template --archive /path/to/private-template.zip
python skills/document-generation/scripts/document_generation.py set-default --profile incident --template private/example
```

Use a template identifier returned by `list-templates`. The example identifier is a placeholder. Public templates are `standard` and `corporate`. Private templates and local defaults live in `templates/document-generation/private/`, ignored by Git. Installation never overwrites an existing template; back it up and explicitly remove it before installing another version. Private packages are supplied separately by their owner and are not covered by the public code license.

For a self-contained client package, provide the public template directory with `--templates-root` (before the subcommand). Legacy/public template management requires only Python; new editorial packs also require the renderer dependencies for validation. For rendering, run `doctor` and install the requirements into a dedicated Python environment if missing, e.g.:

```sh
python -m venv local/document-generation/venv
# Activate environment using your OS/shell, then:
python -m pip install -r skills/document-generation/scripts/requirements.txt
python skills/document-generation/scripts/document_generation.py doctor
python skills/document-generation/scripts/document_generation.py render --input report.json --profile incident --format pdf --output-dir reports
python skills/document-generation/scripts/document_generation.py render --input summary.md --profile executive-summary --format both --output-dir reports
python skills/document-generation/scripts/document_generation.py inspect-reference --pdf reference.pdf --output-dir cache/document-generation
```

See [input and validation](references/input-contract.md). Requirements ranges are tested in the current Linux environment, not yet across every supported platform/interpreter. Always visually inspect final output, even when structural checks succeed.

## Local installation and upgrade

The framework installer registers this skill automatically. To use the optional renderer without touching the framework's shared Python, from the framework root create the following environment once. Use a supported Python (3.11–3.14; current renderer validation is on Linux/Python 3.12).

Windows PowerShell:

```powershell
python -m venv local/document-generation/venv
$docPython = ".\local\document-generation\venv\Scripts\python.exe"
& $docPython -m pip install -r skills/document-generation/scripts/requirements.txt
& $docPython skills/document-generation/scripts/document_generation.py doctor
```

Linux:

```bash
python3 -m venv local/document-generation/venv
doc_python=local/document-generation/venv/bin/python
"$doc_python" -m pip install -r skills/document-generation/scripts/requirements.txt
"$doc_python" skills/document-generation/scripts/document_generation.py doctor
```

Run render commands with that interpreter (or activate its environment). The agent should prefer the dedicated environment when present, check dependencies, and ask before installing them. If Python's venv support is absent, obtain it using the platform's supported Python installation procedure. PDF page inspection can use Poppler (`pdftoppm`); DOCX page inspection can use LibreOffice (`soffice`). These are optional visual tools, not installed by the framework. The CLI doctor reports availability, not guaranteed compatibility; test a render.

For a new private installation, first install the owner-supplied pack, then set the required profile default using the ID from `list-templates`. Set the default back to `corporate` (incident) or `standard` (other profiles) before removing a pack that is still selected. Back up the entire private subtree separately before replacing a pack or manually removing the installation. Normal framework Update / Repair preserves installed packs, settings, ignored reference PDFs and caches, and the optional environment. Restart the client after repair if skills were cached.

Public source releases must come from reviewed tracked Git revisions, not a ZIP of an installed checkout. Separate public skill bundles may contain the canonical skill and the two public template directories only; never include private assets, defaults, source references, caches, environment contents or incident evidence. Web installation/distribution is a separate workflow.

New private editorial PDF styles embed their authorized bundled static TrueType faces without OS installation; install the approved faces separately on devices viewing editable DOCX (not embedded). Never install fonts automatically. Charts/diagrams in DOCX use editable data tables; full visual fidelity and identical pagination are not guaranteed. See [editorial styles](references/editorial-styles.md) for available layouts and [template contract](references/templates.md) for aliases and upgrades.

For preferred legacy/public typography, install approved static TrueType regular/bold faces through the operating system. Linux uses Fontconfig; Windows can resolve registered system/user static fonts and standard Microsoft fallbacks. Variable/unsupported faces may be substituted, and substitutions are reported. Do not copy fonts out of reference PDFs. Native Windows rendering must be validated on the target machine.
