# Executive Summary PDF Branding Override

Optional project-specific branding for the `nf-executive-summary` skill, now rendered by the shared `document-generation` skill.

Place a branding reference PDF here as:

```text
.ai/templates/executive-summary/reference.pdf
```

The document is a visual input only. It is never modified. Extracted visual properties are approximate; use an authorized explicit/private template for reusable logos and exact company branding.

Derived styles use the shared cache at `.ai/cache/document-generation/`. Existing legacy cache files under `.ai/cache/executive-summary/` remain untouched and verified no-logo entries can be migrated. The shared cache checks the source PDF SHA-256 and schema/extractor versions. Source PDFs, caches and private brand assets should not be committed to public repositories. Embedded fonts are never extracted.
