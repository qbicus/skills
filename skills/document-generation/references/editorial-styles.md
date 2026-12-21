# Private editorial styles, schema 1

An optional `editorial` object on a style-v2 document selects a new private
layout family, `flow` (portrait) or `deck` (landscape). The original style-v2
fields and legacy renderer remain compatible. The editorial object is validated
against `assets/schemas/editorial-v1.schema.json`, with geometry expressed in
reference-canvas pixels. The A4 renderer must scale uniformly, preserve content,
and use the exact bundled faces.

The object contains a bounded A4 reference canvas, the cover/light/dark surface
palette, strictly increasing gradient stops (0 to 1), frame and legal text,
content field, cover/statement/closing geometry and typography, six static
font roles, and three transparent artwork roles. All brand values are supplied
by the private pack; the engine does not hardcode a company identity.
The `fonts` mapping declares a unique path, exact PostScript name, numeric
weight and italic style for each of bodyLight, bodyRegular, bodyMedium,
bodyItalic, display and displayItalic. The artwork mapping declares a unique
PNG asset and its exact dimensions for outline, creative and wordmark.

Each referenced file must be present in the private manifest. The installer
and template resolver verify path safety, manifest hashes, schema, actual
static TrueType outlines, Unicode mapping, metrics, identity, weight, italic
style, embedding flags, baseline character coverage, and actual transparent
PNG format/dimensions. Owner approval is still required: checksums and font
metadata do not prove licensing or authenticity. No OTF, arbitrary executable
assets, system font substitutes, or network retrieval. A normal legacy
template has no editorial object and continues to use its original workflow.

The core PDF renderer scales to A4, wraps and paginates paragraphs and lists,
repeats table headers, and paints cover art, vector gradient titles, cards,
images and bar charts. Every displayed string passes the role-specific
coverage check; missing glyphs are rejected, not substituted. The staged
PDF must reopen with embedded CID TrueType fonts and Unicode mapping, and
its body text must match the source content in order before publication.
Long individual table rows are rejected if they cannot fit on a page;
split such rows explicitly. Dedicated statement, closing, multi-column cards, explicit status tables and
numbered summary pages use the validated optional document blocks; see
[input contract](input-contract.md). Optional analytical pages add normalized sliders, segmented dials, conceptual two-set Venn diagrams, positioning maps and highlighted comparisons. Their source values remain searchable and their visual marks use the same coordinates. An optional diagramPalette supplies five dial colours, track, tick and lens. Creative pages include authorized cover art, introducing/concept lockups, cropped moodboards, dark card grids, category pills, quotes and keyword rows. Optional creativePalette supplies dark card, label and URL colours. People-document classification is enforced; privacy review and access-controlled storage remain the operator responsibility. The optional editorial DOCX/both path generates a native editable adaptation, not a PDF replica. Refer to the input contract for exact semantic table equivalents, font installation requirements and fidelity limits. Non-editorial templates retain their existing renderers.

Cross-team reporting pages offer ordered process flows, date-ordered
milestones, categorical line charts, grouped and stacked bar charts, and
captioned data tables. Plots are vector drawings; series names, units,
categories and every source value are searchable in a separate data table.
A timeline uses equal spacing, not a time-scaled axis. See the input contract
for limits, examples and the rules against inventing data or source claims.
