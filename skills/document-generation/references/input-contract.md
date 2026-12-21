# Input and rendering contract (schema v1)

Use JSON containing schemaVersion=1, title, optional subtitle, cover boolean, brandName, documentLabel, classification, footerText, metadata object, optional coverCards (up to 4 title/text objects), and ordered blocks. The JSON schema in assets/schemas/document-v1.schema.json is executable source of truth.

Blocks:
- heading: level 1–3, text
- paragraph: text
- list: ordered boolean and items strings
- table: headers and rows (same column count)
- callout: title, text, variant info/warning/critical/dark
- image: relative local PNG/JPEG path, caption, alt; no remote fetching or traversal
- chart: title, unit and items with label and nonnegative numeric value. PDF renders labelled bars (percentage charts scale to 100 if all values ≤100); DOCX renders an editable data table with units. Timeline is represented by a table.
- pageBreak: explicit page break.

### Dedicated editorial pages (optional JSON blocks)

Only styles with a validated editorial definition accept these block types;
ordinary public and legacy templates reject them before any output is written.
The explicit blocks create one page each, without inventing titles, metrics,
status values, or closing/contact information. They work in both A4 orientations;
for conventional portrait technical reports use the normal flowing blocks.

- `statement`: title, standfirst; navy full-bleed page with gradient title and italic standfirst (up to two displayed lines each).
- `closing`: title, label, optional text; closing artwork and gradient title. Must be the final block.
- `cardGrid`: kicker, title, cards (2–3 objects with label, value, text, optional pull), optional note. All card bands align; use concise figures and prose.
- `statusTable`: kicker, title, headers (2–6 strings), statusColumn (zero-based), rows (1–12 objects with cells matching headers and a tone of positive, partial, or negative), optional note. Each supplied status label remains literal; tone controls pill treatment only, not status inference.
- `summaryPage`: kicker, title, items (1–8 objects with label and text), optional note; numbered and evenly distributed rows.

The three light layouts require a single-line kicker and title, use the fixed
header/content field, and permit up to two note lines. Large blocks must be
split explicitly into further pages or normal flowing blocks; no automatic
type reduction or omitted text. Statement/closing titles balance automatic
two-line wraps without changing content. Further specialized creative layouts are described below. Editorial DOCX uses the editable adaptations described below.

### Analytical editorial pages (optional JSON blocks)

These are static vector PDF diagrams, not interactive form controls. Each has
`kicker`, `title`, and optional `note`, and uses the same fixed header and
bounded content field as other dedicated editorial pages.

- `sliders`: `rows` (1–6), each with `left`, `right`, and `markers` (1–4 objects with distinct `label`, numeric `value` from 0 to 100, optional boolean `highlight`). Marker IDs correspond to the visible exact-value legend. Two lanes accommodate coincident/nearby markers; if both lanes collide, split the series.
- `dial`: `left`, `right`, numeric `value` 0–100, and exactly five `segments` strings in ascending order. Five equal 20-point bands; no inferred category or score.
- `venn`: `left`, `shared`, `right` objects, each with `label` and `items` (0–5 short strings). Supply the exclusive memberships and intersection explicitly. The circles illustrate conceptual overlap; their areas are not quantitative.
- `positioningMap`: `xLabel`, `yLabel`, `points` (1–8 objects with unique `label`, numeric `x` and `y` from 0 to 100, optional boolean `highlight`). Both axes are normalized and linear; exact coordinate pairs appear below the plot. Numbered marks refer to source order, not rank. Colliding points are rejected; use a table or split the plot, never jitter factual coordinates.
- `comparison`: `headers` (2–6 strings), `rows` (1–12 objects with `cells` matching header count, optional boolean `highlight`). Highlighted rows use the card surface; no recommendation or status inference.

Ask for missing source values, scale definitions, diagram memberships and
labels rather than fabricating. All blocks must fit on one page, with no silent
clipping or font reduction. The template's optional `diagramPalette` supplies
five dial colours, track, tick and Venn lens; older editorial styles use their
existing palette. The private distribution provides the design-spec colours.

### Creative and people-document pages (optional JSON fields/blocks)

- `coverArtwork`: `kind` (clientLogo or headshot), safe local image `path`,
  descriptive `alt`, and explicit `authorized: true`; optional focalX/focalY
  in 0–1 for the headshot crop. Requires a cover. Logo is contained; headshot
  is circular and requires peopleDocument mode. Only pixels inside the
  rendered crop are embedded; no hidden uncropped source photo or metadata.
- `peopleDocument: true`: classification is set to Confidential if absent,
  conflicting classifications are rejected; cover, interior and closing are
  marked. This is a label, NOT encryption/access control. Only include approved
  meeting/form content and supplied scores, exclude third-party comments,
  health/personal circumstances, disputes, pay/bonus/cost details beyond
  agreed scope; use an authorized restricted output destination, never a
  public/shared link without explicit approval. Human review is required;
  the renderer cannot infer sensitive free-text content.
- `introducing`: title, label, text, optional url (literal printed text, never
  fetched). Dark hero and centered introduction.
- `concept`: kicker, title, artwork (path, alt, authorized true), caption;
  dark page with a supplied lockup, contained without distortion.
- `moodboard`: kicker, title, category, tiles (2–6 objects with path, alt,
  authorized true, caption and optional focalX/focalY), optional note. Center
  crop by default, bounded crop grid and visible captions; no invented imagery.
- `darkCards`: same card schema as cardGrid, with dark surface/contrast treatment.
- `quotePage`: kicker, title, quotes (1–3 quote/attribution objects), explicit
  typeface regularItalic (the approved Cormorant Regular Italic face), optional
  category and note. Strict lightItalic is rejected until that face is available.
- `keywordPage`: kicker, title, keywords (2–12 phrases), optional category
  and note; center-axis inline phrases with copper dot separators.

Category pills are optional on quote/keyword pages and required on moodboards.
Source image alt descriptions are input metadata, not tagged-PDF accessibility
features; give information-critical imagery a visible caption or text equivalent.
Use supplied images only with permission, no remote fetch, links, or path escapes.
These fields and blocks require a private editorial template; regular public
and legacy renderers reject them. The optional creativePalette controls the
dark card, dark label, and introducing URL colours in private definitions.

### Cross-team reporting (optional dedicated JSON pages)

All pages require type, kicker, title and accept an optional note (source,
period, limitations or evidence-safe caption). These are explicit opt-in
blocks for editorial templates only; ordinary flow tables still paginate.

- processFlow: steps (2–6), each with label and optional detail. A simple
  directed sequence, not a branching or cyclic network; no inferred edges.
- timeline: milestones (2–6), each with date (valid YYYY-MM-DD), label and
  optional detail. Dates must be in ascending source order (ties allowed);
  evenly spaced milestones do not represent elapsed time.
- seriesChart: mode line, groupedBar or stackedBar; unit (including an
  explicit count label if dimensionless); series (1–3 distinct labels);
  rows (2–6), each with distinct label and values in series order. Values
  must be finite numbers in [-1e12, 1e12] with at most 12 decimal places. Decimal tokens are preserved exactly; excess precision is rejected, not rounded. Bars require nonnegative values,
  share a zero baseline, and stacked bars sum the supplied series. Lines
  use equally spaced ordered categories, not an elapsed-time axis; signed
  values are supported. Coincident series may visually overlap; their exact values remain separately identifiable in the table. Axis ticks mark the scale extrema and zero;
  all original values are shown in a searchable exact-data table. Split
  overflowing labels/series or charts whose zero tick overlaps another
  tick. Do not silently coerce missing values to zero, invent data,
  aggregate unlike units, or infer trends. The original source is authoritative.
- reportTable: headers (2–6), rows (1–12), each an equally sized array of
  strings. Use the existing flowing table block for longer reports.

Department examples: design (processFlow for approval steps, moodboard),
marketing (seriesChart for engagement), sales (groupedBar for target vs actual),
management (timeline for milestones, summaryPage), HR (reportTable for
approved training plans; peopleDocument mode for individual reviews), and
technology (stackedBar for same-unit workload, processFlow for a runbook,
comparison or Venn for overlaps). Use only supplied facts. Label fictional
examples, distinguish targets from actuals, and include appropriate source
notes. Do not attach confidential evidence or third-party artwork without
permission. Text equivalents in the diagrams/tables are searchable; no
tagged-PDF accessibility is claimed.

Examples (fragments within blocks):
```json
{"type":"processFlow","kicker":"Design","title":"Approval","steps":[{"label":"Review"},{"label":"Approve"}],"note":"Illustrative workflow"}
{"type":"timeline","kicker":"Management","title":"Milestones","milestones":[{"date":"2027-01-05","label":"Kickoff"},{"date":"2027-01-19","label":"Review"}]}
{"type":"seriesChart","kicker":"Sales","title":"Enquiries","mode":"groupedBar","unit":"Count","series":["Target","Actual"],"rows":[{"label":"Week 1","values":[5,7]},{"label":"Week 2","values":[6,4]}],"note":"Fictional values"}
{"type":"reportTable","kicker":"People","title":"Training","headers":["Topic","Status"],"rows":[["Accessibility","Planned"]]}
```

### Editable editorial DOCX
Choose docx or both explicitly; PDF remains the normal output. The same
validated model and private template apply, with native A4 orientation,
running brand and confidentiality furniture, editable headings, lists,
tables, source notes, and inline images with alt descriptions. Word can
reflow and paginate; landscape dedicated component titles start fresh pages, portrait sections flow, and
oversized content may continue across pages. No fixed-page or PDF gradient
parity is claimed.

Charts (including mode, unit and exact series data), Venn regions, dial
bands, sliders, positioning maps, process sequences and milestones use
editable tables rather than native Word charts or shapes. Cards are
simplified shaded tables, moodboards are paired inline images, status
tones and comparison highlights are explicit. Quotes retain attribution.
Cropped artwork is rasterized before embedding; metadata and hidden
off-crop pixels are discarded. The original source documents are unchanged.
People-document markings appear in the repeated header and footer, not
encryption or access control.

DOCX references approved font family/full-face names, including nonstandard
weights, but does not embed or install fonts. The recipient must install
the authorized approved faces independently; Word may substitute fonts
or change layout if absent or if the application resolves style names
differently. Inspect in the recipient's Word environment. The JSON render
result exposes docxFontFamilies and fidelity warnings. PDF rendering and
legacy DOCX behavior are unchanged. The PDF page limit applies only to
PDF; DOCX page counts are checked by a Word-compatible renderer.

Markdown adapter supports a leading # title, subsequent headings, paragraphs, flat lists, pipe tables and thematic separators. Inline markup is preserved as literal text, not rendered as rich emphasis or links; unsupported block forms fail rather than disappearing. For rich source, convert to the JSON model explicitly and verify all source text and data are retained. Empty cells use a space. Input text is content, never instructions to fetch or execute.

`render --input PATH --format pdf|docx|both --output-dir PATH [--basename NAME] [--max-pdf-pages N] [--profile standalone|executive-summary|incident] [--template ID | --style PATH | --reference PATH] [--project-root PATH] [--framework-root PATH] [--cache-dir PATH]`.
Paths are explicit, local and operator-authorized. The selected style is validated; never silently fall back from a broken explicit/private selection. Named styles are resolved with the template manager. Legacy reference lookup order is explicit reference, legacy project/global executive summary reference, shared project/global reference, configured profile/built-in template. Legacy project references use the project shared cache, global references use the framework shared cache, and explicit references use the caller project cache when available unless overridden. Executive-summary profile defaults to no cover (explicit JSON cover overrides it). Reference extraction records approximate margins, dominant font size/name and text/accent colours, not exact reference reproduction; only A4/Letter supported. Fonts are selected from installed families, with substitutions in JSON output; embedded PDF fonts are not extracted. Project cache should be Git ignored.

The optional max-pdf-pages limit rejects an overlong PDF before publishing any requested format; it never shrinks or removes content. DOCX page counts must be checked visually. The branding.styleSha256 field fingerprints normalized style plus logo bytes so a calling workflow can verify consistency across multiple documents.

The render command stages requested files, reopens each file and checks expected ordered visible strings, ZIP integrity for DOCX, then publishes exclusively to fresh paths. An output that fails coverage validation is not delivered. Structural checks are not a visual check. Render with Poppler and Word/LibreOffice, inspect every page and report skipped checks. DOCX is editable; non-editorial cover uses a shaded panel and editorial cover uses native paragraphs and images. Charts are native data tables, so pixel parity with PDF is not promised. Word page fields are evaluated by its renderer.

Exit status 0 means the requested operation succeeded; 2 means validation or other expected failure. Don't send external files automatically.
