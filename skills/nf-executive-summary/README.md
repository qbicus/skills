# NF Executive Summary

Purpose: create the stakeholder-facing communication artifact between approved design and `nf-tasks`.

## Default behavior

- reads the approved specs, design and relevant decisions;
- always writes `_localnotes/<feature>/executive-summary.md`;
- translates approved features into PM/product/stakeholder language without changing scope;
- does not become the source for task decomposition;
- offers PDF only after Markdown is created, unless an explicit or prior preference already resolves the choice;
- delegates requested PDF generation to `document-generation` using the executive-summary profile;
- preserves legacy project/global branding override paths and uses the shared standard style when there is no configured override;
- outputs no DOCX unless a separate user request outside this workflow specifies it.

See [PDF handoff](references/pdf-style-rules.md) for executable invocation, reference precedence and output verification. The old assets/standard-style.json is retained unchanged for compatibility; it is not an independently maintained template. The canonical templates now live under the framework's templates/document-generation directory.

## Example prompts

- Use nf-executive-summary for customer-import from the approved specs.md and design.md.
- Generate the executive summary and also create the PDF version.
- Use .ai/templates/executive-summary/reference.pdf as the branding reference.
