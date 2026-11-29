---
version: 1
slug: "docs-index-html"
primary_target: "docs/index.html"
related_targets: ["maintainer/generate.py"]
---

# Documentation shell

Mode: Read. Platform: web. Scope: the existing index and research pages. Build path: code-led, as required for documentation. The user's complete visual/layout brief is the approved direction; this is not an open concept selection.

## Direction contract

THESIS: Technical documentation with persistent wayfinding around an unchanged article; replace the broad one-column presentation with a documentation shell.

OWN-WORLD: White surfaces, quiet neutral dividers, a restrained teal navigation accent, system sans text and a readable monospace code voice. No borrowed LangChain logo or product copy.

STORY: Developers locate an existing workflow or reference in the left rail, read the complete original material in the center, and use heading-derived contents to maintain their place. Existing native disclosures and URLs remain available.

FIRST VIEWPORT: At desktop, a roughly 248px left navigation rail, a centered reading region with a 60?75-character text measure, and a roughly 208px right contents rail. Keep the exact existing heading, introductory copy, and opening content. Narrow layouts use accessible navigation and contents disclosures; code and tables scroll inside their containers.

FORM: seed: none (pinned). User: "looks like the official line chain docs a left side bar for navigation a clean centred content column a right side table of contents clear typography tidy code blocks and a light minimal look". Official reference: https://docs.langchain.com/oss/python/langchain/overview.

FINISH: unreviewed and undocumented is unfinished; this build ends with the finish review, the verdict, DESIGN.md, and every shipping raster carrying its provenance

## Constraints

All original content, code whitespace, tables, IDs, and destinations remain intact. New navigation chrome is marked separately so the independent comparator cannot mistake duplicated labels for preserved source content. No new factual claims, remote assets, product behavior, research, or provider calls. Preserve the architecture content in the existing DESIGN.md when documenting the built visual system.
