"""Shared static documentation shell; article text is supplied unchanged."""
from __future__ import annotations

import html
from collections.abc import Sequence
from dataclasses import dataclass, field
from html.parser import HTMLParser
from pathlib import Path
from typing import Literal
from urllib.parse import quote

STYLE = Path(__file__).with_name("site.css").read_text(encoding="utf-8")
SCRIPT = Path(__file__).with_name("site.js").read_text(encoding="utf-8")
_VOID = frozenset({"area", "base", "br", "col", "embed", "hr", "img", "input", "link", "meta", "param", "source", "track", "wbr"})


@dataclass
class _Heading:
    level: int
    target: str
    section: str
    parts: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return " ".join("".join(self.parts).split())


@dataclass
class _Card:
    section: str
    target: str = ""
    parts: list[str] = field(default_factory=list)

    @property
    def label(self) -> str:
        return " ".join("".join(self.parts).split())


class _Outline(HTMLParser):
    """Read existing headings/targets, never rewrite the supplied article."""

    def __init__(self) -> None:
        super().__init__(convert_charrefs=True)
        self.headings: list[_Heading] = []
        self.cards: list[_Card] = []
        self._stack: list[tuple[str, str]] = []
        self._cards: list[_Card] = []
        self._heading: _Heading | None = None
        self._summary = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        identifier = values.get("id") or ""
        section = next((target for name, target in reversed(self._stack)
                        if name == "section" and target), "main")
        if tag == "details":
            self._cards.append(_Card(section))
        if self._cards and identifier and not self._cards[-1].target:
            self._cards[-1].target = identifier
        if tag == "summary":
            self._summary += 1
        if tag in {"h2", "h3"} and not self._cards:
            self._heading = _Heading(int(tag[1]), identifier or section, section)
        if tag not in _VOID:
            self._stack.append((tag, identifier))

    def handle_data(self, data: str) -> None:
        if self._heading is not None:
            self._heading.parts.append(data)
        if self._summary and self._cards:
            self._cards[-1].parts.append(data)

    def handle_endtag(self, tag: str) -> None:
        if tag in {"h2", "h3"} and self._heading is not None:
            if self._heading.label:
                self.headings.append(self._heading)
            self._heading = None
        if tag == "summary":
            self._summary = max(0, self._summary - 1)
        if tag == "details" and self._cards:
            card = self._cards.pop()
            if card.target and card.label:
                self.cards.append(card)
        for index in range(len(self._stack) - 1, -1, -1):
            if self._stack[index][0] == tag:
                del self._stack[index:]
                break


def _fragment(target: str) -> str:
    return "#" + quote(target, safe="-._~")


def _navigation_extra(
    outline: _Outline, *, deep_dive_links: Sequence[tuple[str, str]] = (),
    prefix: str = "", open_reviews: bool = False,
) -> str:
    groups: list[str] = []
    if deep_dive_links:
        items = "".join(
            f'<li><a href="{html.escape(prefix + target, quote=True)}">{html.escape(label)}</a></li>'
            for target, label in deep_dive_links
        )
        opened = " open" if open_reviews else ""
        groups.append(f'<details{opened}><summary>Agent &amp; IDE reviews</summary><ul>'
                      + items + '</ul></details>')
    for section in ("workflows", "techniques", "claims"):
        cards = [card for card in outline.cards if card.section == section]
        if not cards:
            continue
        title = next((heading.label for heading in outline.headings
                      if heading.section == section and heading.level == 2), section.title())
        items = "".join(f'<li><a href="{_fragment(card.target)}">{html.escape(card.label)}</a></li>'
                        for card in cards)
        opened = " open" if section == "workflows" else ""
        groups.append(f'<details{opened}><summary>{html.escape(title)}</summary><ul>{items}</ul></details>')
    return ('<div class="docs-navigation-extra" data-docs-chrome>' + "".join(groups) + "</div>"
            if groups else "")


def render_page(
    title: str, body: str, *, as_of: str, prefix: str = "",
    has_benchmarks: bool = False,
    deep_dive_links: Sequence[tuple[str, str]] = (),
    page_kind: Literal["index", "research", "benchmarks", "deep-dive"] | None = None,
    seo_head: str | None = None,
) -> str:
    kind = page_kind or ("research" if prefix else "index")
    outline = _Outline()
    outline.feed(body)
    seen: set[str] = set()
    contents: list[str] = []
    for heading in outline.headings:
        if heading.target in seen:
            continue
        seen.add(heading.target)
        contents.append(f'<li class="toc-level-{heading.level}"><a href="{_fragment(heading.target)}">'
                        f'{html.escape(heading.label)}</a></li>')
    toc = ('<aside id="docs-toc" class="docs-toc" aria-label="On this page" data-docs-chrome>'
           '<details open><summary>On this page</summary><ol>' + "".join(contents)
           + '</ol></details></aside>')
    current = {"index": "Overview", "research": "Research", "benchmarks": "Benchmarks",
               "deep-dive": "Agent & IDE caching"}[kind]
    primary = "".join(
        f'<a href="{html.escape(prefix + target, quote=True)}"'
        + (' aria-current="location"' if label == current else "")
        + f'>{label}</a>'
        for label, target in (("Overview", "index.html"), ("Workflows", "index.html#workflows"),
                              ("Techniques", "index.html#techniques"), ("Claims", "index.html#claims"),
                              ("Research", "index.html#research"))
    )
    if deep_dive_links:
        primary += (f'<a href="{html.escape(prefix + "deep-dive/index.html", quote=True)}" '
                    'data-docs-chrome'
                    + (' aria-current="location"' if kind == "deep-dive" else "")
                    + '>Agent &amp; IDE caching</a>')
    if has_benchmarks:
        primary += (f'<a href="{html.escape(prefix + "benchmarks/index.html", quote=True)}" '
                    'data-docs-chrome'
                    + (' aria-current="location"' if kind == "benchmarks" else "")
                    + '>Benchmarks</a>')
    headline = title if kind == "benchmarks" else "Optimize reuse. Preserve behavior."
    intro = ('' if kind == "benchmarks" else
             '<p class="intro">A local audit, review and observation workflow with scoped source '
             'evidence, reversible changes and independent quality checks.</p>')
    asset_prefix = html.escape(prefix, quote=True)
    head_title = (seo_head if seo_head is not None else
                  f'<title>{html.escape(title)} | LiteLLM Cache Optimizer</title>')
    return ("<!doctype html>\n<html lang=\"en\"><head><meta charset=\"utf-8\">"
            '<meta name="viewport" content="width=device-width, initial-scale=1">'
            f'{head_title}'
            f'<link rel="stylesheet" href="{asset_prefix}styles.css">'
            f'<script src="{asset_prefix}site.js" defer></script></head><body>'
            '<a class="skip" href="#main">Skip to content</a>'
            '<div class="docs-topbar" data-docs-chrome><div class="docs-topbar-inner">'
            '<button id="docs-menu-toggle" type="button" aria-label="Toggle navigation" '
            'aria-controls="docs-navigation" aria-expanded="false">'
            '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.8" '
            'stroke-linecap="round" aria-hidden="true"><path d="M4 6h16M4 12h16M4 18h16"/></svg></button>'
            f'<a class="docs-brand" href="{asset_prefix}index.html">LiteLLM Cache Optimizer</a>'
            '<a class="docs-repository" href="https://github.com/sandeshbagmare/litellm-cache-optimizer">'
            'GitHub</a></div></div>'
            '<button class="docs-backdrop" id="docs-backdrop" type="button" '
            'aria-label="Close navigation" tabindex="-1" data-docs-chrome></button>'
            '<div class="docs-shell"><header class="docs-intro">'
            '<div class="docs-context">Evidence-driven prompt caching</div>'
            f'<h1>{html.escape(headline)}</h1>{intro}'
            '<nav id="docs-navigation" class="docs-sidebar" aria-label="Main navigation" '
            f'data-page-kind="{kind}">'
            f'<div class="primary-links">{primary}</div>'
            f'{_navigation_extra(outline, deep_dive_links=deep_dive_links, prefix=prefix, open_reviews=kind == "deep-dive")}'
            '</nav></header>'
            f'{toc}<main id="main">{body}</main><footer class="docs-footer">'
            f'Stored knowledge as-of {html.escape(as_of)}. '
            'Reverify applicable primary sources for each run. Synthetic evidence is not a '
            'provider measurement.</footer></div></body></html>\n')
