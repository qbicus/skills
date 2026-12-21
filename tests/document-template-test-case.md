# Tester case: document template foundation

Prerequisite: Python 3.11–3.14 and framework checkout. Run commands from the framework root.

1. Run `python -m unittest discover -s tests -p "test_*.py" -v`.
2. Run `python skills/document-generation/scripts/document_generation.py list-templates`. Expect standard and corporate; no private brand on a fresh checkout.
3. Resolve incident profile via `resolve-template --profile incident`; expect corporate. Executive-summary expects standard. Explicit `--template standard` overrides selection.
4. In a disposable directory (copy only public templates), run the CLI with `--templates-root PATH` before `install-template --archive PATH_TO_AUTHORIZED_PACK`. Expect a private template entry. Set incident default with `set-default --profile incident --template private/ID` using the returned ID. Verify subsequent resolution, and verify explicit corporate still works.
5. Modify a copied private asset; expect checksum error. Remove the configured private pack; expect error, not another brand. Reinstall only after explicit removal/back-up. Automated tests cover unsafe paths, symlink entries and duplicate/undeclared files.
6. Verify `git check-ignore templates/document-generation/private/settings.json` returns the path; public templates are not ignored. Do not copy private packs into a public release or force-add their files.

This checkpoint tests template management only, not PDF/DOCX rendering or client-specific web installation.

## Stage 5.2 rendering
1. Run doctor; install missing libraries into isolated environment as needed. Run full unit suite again, with no rendering tests skipped.
2. Run render using a synthetic JSON document and both formats with corporate template into an empty output folder. Inspect all PDF pages and render DOCX via LibreOffice/Word, inspect all pages. Confirm title, cards, table, charts/values, page numbers and labels. DOCX chart is an editable table.
3. Repeat with separately installed authorized private pack and verify logo, private palette, correct profile and generic explicit override.
4. Exercise long tables and paragraphs, bad schema, missing image, invalid cache, output overwrite refusal, Markdown limitation, reference cache hit and invalidation on modified source. No source text or fonts stored in cache. Review approximate extraction against reference before reporting branding fidelity.
5. Confirm no private output or cache is copied into the public package; keep project and global document cache ignored.


## Private font assets and aliases

1. Install an authorized test pack that declares a TrueType file directly under
   `assets/fonts/` and an associated plain-text licence notice in its manifest.
   Expected: both files are installed and hash-checked. Modify the font file and
   resolve the template again: it must fail rather than fall back. Format and
   glyph checks are renderer responsibilities, not proof supplied by installation.
2. Repeat with an undeclared file, a font elsewhere, an OTF, nested font folder or
   executable. Expected: installation fails without publishing the staged pack.
3. Add an alias to the existing ignored `private/settings.json`:

   ```json
   {"schemaVersion":1,"defaults":{},"aliases":{"private/example-legacy":"private/example"}}
   ```

   Resolve `private/example-legacy`. Expected: canonical ID `private/example`,
   alias recorded, unchanged physical template. Set the profile default through
   the alias: the setting retains the alias mapping and stores the canonical ID.
4. Configure a missing target, a chain, self-alias or public target. Expected:
   resolution of the configured alias fails; explicit known canonical templates
   remain selectable. A physical template with a matching slug takes precedence
   and corruption of that physical template is never hidden by the alias.


## Editorial private template asset validation

1. Install a valid private editorial style with the six distinct, authorized
   static TrueType faces and three transparent PNG roles. Resolve the template
   and run `validate-style` against its declared style file. Expect actual
   format/identity/weight/italic/embedding/character-coverage and PNG checks.
2. Alter a bundled asset. Expect a checksum error. Recalculate the manifest
   only in a synthetic fixture and try a wrong font, invalid font bytes,
   restricted embedding flags, missing baseline characters, or opaque/wrong-size
   artwork. Expect rejection before the archive is published; correct hashes
   alone are not sufficient. Missing and duplicate roles are rejected.
3. Try an invalid gradient, canvas geometry, or mismatched orientation.
   Expect a validation error. An explicit editorial style without its private
   manifest must also fail.
4. Actual displayed text coverage is checked per role; a missing Unicode
   character fails explicitly without substitution or published output.
5. Render a synthetic editorial PDF with a cover, heading, long text and
   table. Verify A4 portrait/landscape dimensions, embedded CID TrueType
   fonts with Unicode mapping (including clipped vector gradient title),
   order and completeness of body text, repeat table headers and no extra
   blank page after a final page break. Inspect rendered pages visually.
6. Request DOCX or both for an editorial template: expect explicit refusal
   without partial output until the editable renderer is implemented.
   Existing templates retain their previous renderer.


## Dedicated editorial page tests

1. Render an explicit cover + statement + status table + card grid + numbered
   summary + closing in both orientations. Expect exactly six pages, including
   no extra blank continuation page. Check all six approved bundled roles in
   `pdffonts` and inspect the dark full-bleed surface, fixed light-page header,
   status pills with explicit positive/partial/negative tones, matching card
   label/figure/body bands, balanced rows and closing artwork.
2. Insert a normal flow paragraph and explicit page break between dedicated
   pages. Expect the original content once, in source order; no empty pages.
3. Try a mismatched status column, unknown tone, closing followed by another
   block, overflowing statement, or max-PDF-pages shorter than required.
   Expect explicit validation failures without partially published files.
4. Request dedicated blocks using a legacy or public template. Expect explicit
   unsupported-template failure; existing ordinary blocks still work.


## Analytical page tests

1. Render the slider, dial, Venn, positioning map and comparison blocks in both
   private orientations; inspect the vector geometry and exact visible data,
   including fractional and coincident slider values; confirm six pages with
   cover and no extra blank sheets, searchable CID TrueType fonts and no clip.
2. Supply out-of-range scores/coordinates, duplicate marker labels, excess
   region members or mismatched comparison cells; expect validation errors.
3. Supply three coincident slider markers or overlapping map points; expect
   explicit rejection rather than deceptive jitter or lost labels. Use
   a separate series/table. Inspect the 0 and 100 boundary positions.
4. Check private dial palette colours against design specification; verify
   existing styles without the optional palette continue to render normally.


## Creative and confidential people-document tests

1. Render a synthetic approved client crest cover, introducing, concept,
   moodboard, dark cards, quotes, keywords, closing in both orientations. Inspect
   crop geometry, captions, category pills, source ordering and font audit.
2. Use a synthetic headshot with peopleDocument=true. Expect Confidential on
   every page including cover and closing; verify the embedded square crop and
   transparent corner rather than an uncropped hidden original image.
3. Reject unauthorized artwork, traversal, headshot without peopleDocument,
   conflicting classification, coverArtwork with cover disabled, and strict
   Light Italic quote request. No fallback or automatic publication.
4. Operator reviews approved HR content, data minimization and restricted
   destination; Confidential marking does not encrypt a PDF.

### Cross-team reporting editorial pages
- Render a two-to-six-step process, chronological milestones, one line chart
  (including a negative value), grouped bars, stacked bars and a report table
  in both A4 orientations using a private editorial template. Check arrows,
  chronological dates, chart baseline and stack totals, marker legends,
  exact source values in the visible data table, and searchable captions.
- Check zero-only charts, fractional values, invalid dates and ordering,
  duplicate categories/series, invalid table/series lengths and negative bars.
  Reject incorrect input and oversized dedicated pages without publishing PDF.
- Confirm the flow is sequential, timeline spacing is conceptual, and charts
  use ordered categorical axes, not time interpolation. No automatic pages,
  source invention or data transformation. Public/legacy templates fail closed
  on dedicated blocks. Editorial DOCX uses editable semantic equivalents documented in the input contract.

### Editable editorial DOCX
- Run DOCX-only and both with all dedicated block families; reopen ZIP and Word XML,
  check native paragraphs/tables, exact source order, chart modes/units and numeric
  values, callout severity, tone/highlights and no unexpected PDF for DOCX-only.
- Confirm A4 portrait/landscape orient and sizes, correct template default and
  explicit selection, referenced approved font families/full-face names; fonts
  are not embedded. Install permitted fonts separately and inspect Word or
  LibreOffice render, checking wrapping, breaks, pictures, captions and running
  furniture. Document page counts may differ from PDF.
- Confirm confidential label in repeated header/footer and source image permission,
  crop alpha/hidden-RGB removal, metadata cleanup and alt descriptions. Never
  interpret marking as encryption. Failure must not publish incomplete outputs.
- Confirm ordinary public/legacy DOCX remains unchanged and rejects dedicated blocks.
