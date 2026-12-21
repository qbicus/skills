# Template discovery and pack contract

The local canonical root is `<framework>/templates/document-generation/`; a standalone client can explicitly pass its packaged root. Standard and generic corporate are built-in; private names are namespaced as `private/<id>`. IDs are lowercase portable slugs. Public IDs cannot be shadowed. The optional `aliases` mapping in private/settings.json accepts private identifiers as keys and targets (for example `private/example-legacy` to `private/example`). Aliases cannot chain or point to themselves or public templates. Existing physical templates always win; corrupt ones never fall through to aliases. Defaults set through the CLI are pinned to the canonical target; existing settings without aliases continue to work.

Resolution: explicit template > configured profile default > corporate for incident, standard for other profiles. Private defaults are opt-in, per profile, stored in the ignored `private/settings.json`. An invalid explicitly selected or configured template fails visibly. Executive summary reference PDF precedence remains explicit, project legacy path, global legacy path, then shared defaults; reference extraction now uses a separate hash-checked visual cache. Offers no automatic logo extraction; use an authorized explicit template for branding.

A private ZIP contains exactly one top-level slug directory, `manifest.json`, `style.json` and declared assets/docs. Manifest schema 1 records id, templateVersion, visibility=private and an object mapping relative file paths to SHA-256 digests (all files except manifest itself). Style schema 2 id/version must match. Only relative portable paths are allowed; never accept traversal, symlinks, duplicate/case-aliased paths, executable files or undeclared assets. Only PNG/JPEG artwork, JSON style, README.md, and private TrueType font files and plain-text licence notices directly under assets/fonts/ are accepted. The installer checks declared bytes, paths and hashes; font format, embedding permission and coverage must also be checked by the selected renderer before use. No OTF files, executables, font downloads or global font installations. Size bounds prevent oversized packages. Hashes detect corruption, not authenticity; obtain packs from an authorized owner. Installation into an existing directory is refused; no silent updates.

Manifests, style-schema checks, asset checks, approximate extraction and rendering are implemented. The cache includes source path/hash, extractor/dependency version, baseline/style hashes and no source report text. A validated legacy cache without logo can be normalized and migrated; legacy logo cache is re-extracted without artwork rather than trusted without hashes. Keep project .ai/cache/document-generation/ and framework cache/document-generation/ out of source control; never include private references or cache in public packages. Public packaging must allowlist standard/corporate and must not copy private/ even if it is ignored by Git. Never distribute private config, source PDFs or evidence.

New private editorial definitions use the optional, strictly validated [editorial style contract](editorial-styles.md). The editorial loader checks actual bundled font and image assets; it requires the rendering dependencies. Legacy template operations remain dependency-free.

### Private editorial pack install/upgrade

After upgrading the framework code and dedicated renderer environment, run
doctor. Keep private pack ZIPs, files and settings out of Git/public
distribution. Back up the entire private directory, including settings.json,
outside the template root before changing anything. Retain the old physical
template as a selectable legacy template; do not overwrite it.

Install each new single-template ZIP with
`document_generation.py --templates-root ROOT install-template --archive ZIP`
(the command refuses an existing ID). Resolve each new ID explicitly before
changing defaults. An update to the same ID requires moving the backed-up old
directory outside the private directory first; keep its backup, install the
replacement through the validated command, and restore the old directory if
validation or acceptance fails. Never merge unverified files into an existing
template. Restore settings.json from the same backup to roll back defaults.

When all new IDs are installed, verify any private aliases (legacy aliases point
to real physical IDs, not other aliases); apply approved profile defaults with
`set-default --profile standalone --template private/ID` and repeat for
executive-summary and incident only if approved. Resolve every profile and
legacy alias; test explicit portrait, landscape and legacy. Generate a PDF-only
smoke test and positive DOCX-only/both when requested, verify font/branding and
content. For editable Word output, recipients need the authorized font faces
installed using their normal approved OS procedure; no framework installer
automatically installs private fonts. PDF requires no OS font installation.
