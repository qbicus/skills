---
name: document-generation
description: "Generate PDF and optional DOCX documents from approved content using reusable standard, corporate or privately installed document templates. Resolve and validate branding, preserve factual content, and verify requested deliverables."
---

# Document Generation

## Skill information

- Author: Virgil Cristea
- Maintainer: Virgil Cristea
- Project: AI Framework
- Version: 1.1.0
- License: MIT

Shared document formatting skill for standalone use or invocation by a parent workflow. The parent owns facts, evidence, approval, requested formats and output destinations. This skill must never send external communications, change incident evidence, or invent source content.

## Workflow

1. Confirm source content, requested formats, and approved output location. Honor explicit format choices; ask about DOCX only when the parent/user has not already decided. Do not create an unrequested editable copy.
2. Resolve a named template with the template CLI; use explicit selection before configured defaults. Preserve existing reference-PDF precedence for executive summaries; see [template contract](references/templates.md). A missing or invalid configured private template is an error, not permission to silently use another brand.
3. Apply the validated style to the same approved content. Reference documents are visual inputs only; never reproduce their report text or extract embedded font binaries. Do not fetch remote template assets.
4. Generate only requested files; check content coverage, page breaks, table wrapping, font substitutions and output integrity. Inspect rendered pages where possible and report missing verification explicitly.
5. Return actual file paths, chosen template/version, output formats, warnings and validation results. The calling workflow handles other deliverables.

For people/performance review documents, opt in to peopleDocument mode, confirm source permission and confidential output destination, use only approved statements and supplied scores, exclude unnecessary third-party and sensitive personal details, and never distribute automatically. A Confidential label is not access control. Explicitly approve any supplied headshot, crest, or creative artwork and quote attribution. See the input contract for optional creative, analytical and cross-team reporting layouts. Select only components that support the approved content; use exact source values and visible units, chronological dates, and source notes rather than inferring missing values or adding unnecessary pages.

Private packages are separate from public skill distributions. Never commit or archive private assets, configuration, source reference PDFs or evidence into the public framework.

## Executable workflow

Use the dedicated framework-local interpreter at `local/document-generation/venv/bin/python` (Windows: `local/document-generation/venv/Scripts/python.exe`) if present; otherwise use the compatible Python interpreter. See the skill README for setup. Use `scripts/document_generation.py doctor` before rendering. If libraries are missing, give instructions to install the pinned-range requirements in an isolated environment; do not install globally without approval. Use the JSON input contract for rich reports, converting Markdown faithfully where the bounded adapter is insufficient. Run `render --input PATH --format pdf|docx|both --output-dir PATH` with the appropriate profile/template/reference. Use a fresh output destination; renderer refuses overwrite. Read [input and validation](references/input-contract.md) and [template contract](references/templates.md).

The command reopens produced files and checks expected text in order and DOCX ZIP integrity. This is structural validation only. Render the pages and inspect layout, fonts, charts, headers, footers, all content and page count before reporting visual validation. State any fallback or inability to inspect. DOCX charts and editorial diagrams are editable data tables; editorial covers use native paragraphs and images and non-editorial covers use shaded panels rather than full bleed. Editorial Word output references approved font families/full-face names without embedding; recipients must install the authorized faces separately and verify layout. PDF reference extraction is approximate; use approved explicit templates for exact branding. Never send or publish files automatically.
