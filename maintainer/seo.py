"""Static metadata; no visible copy is changed and no ranking benefit is asserted.

Format references checked 2026-11-29: https://ogp.me/, https://llmstxt.org/,
https://schema.org/SoftwareSourceCode, https://schema.org/BreadcrumbList,
https://developers.google.com/search/docs/crawling-indexing/sitemaps/build-sitemap.
Project facts come from this repository's README, pyproject.toml and MIT LICENSE.
"""
from __future__ import annotations

import html
import json
import re
import xml.etree.ElementTree as ET
from collections.abc import Iterable
from html.parser import HTMLParser
from pathlib import Path

SITE_URL = "https://sandeshbagmare.github.io/litellm-cache-optimizer/"
REPOSITORY_URL = "https://github.com/sandeshbagmare/litellm-cache-optimizer"
PROJECT = "LiteLLM Cache Optimizer"
HOME_DESCRIPTION = (
    "A local audit, review and observation workflow with scoped source evidence, "
    "reversible changes and independent quality checks."
)
SOCIAL_CARD = Path(__file__).with_name("assets") / "social-card.png"
SOCIAL_ALT = (
    "LiteLLM Cache Optimizer. Optimize reuse. Preserve behavior. "
    "Evidence-driven prompt caching."
)
_SITEMAP_NS = "http://www.sitemaps.org/schemas/sitemap/0.9"
_COVERAGE_PATH = "research/V01-user-verification-2026-11-29.html"
_TITLE_LIMIT = 60


def _canonical(path: str) -> str:
    if (not re.fullmatch(r"[A-Za-z0-9_./-]*", path)
            or path.startswith("/")
            or any(part in {".", ".."} for part in path.split("/"))
            or "//" in path):
        raise ValueError("Expected an unambiguous site-relative path without URL components")
    if path == "index.html":
        path = ""
    elif path.endswith("/index.html"):
        path = path[:-len("index.html")]
    return SITE_URL + path


class _Paragraph(HTMLParser):
    """Read existing prose without treating code samples or scripts as a summary."""

    def __init__(self) -> None:
        super().__init__()
        self.parts: list[str] = []
        self.reading = False
        self.done = False
        self.blocked = 0
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        if tag in {"pre", "script", "style"}:
            self.blocked += 1
        if tag == "details":
            self.hidden += 1
        if tag == "p" and not self.blocked and not self.hidden and not self.done:
            self.reading = True

    def handle_endtag(self, tag: str) -> None:
        if tag == "p" and self.reading:
            self.reading = False
            self.done = True
        if tag in {"pre", "script", "style"}:
            self.blocked = max(0, self.blocked - 1)
        if tag == "details":
            self.hidden = max(0, self.hidden - 1)

    def handle_data(self, data: str) -> None:
        if self.reading and not self.blocked:
            self.parts.append(data)


def _description(topic: str, body: str, path: str, canonical: str) -> str:
    if canonical == SITE_URL:
        return HOME_DESCRIPTION
    if canonical == SITE_URL + "benchmarks/":
        return (
            "Public agent-repository benchmark methods and local request-boundary checks. "
            "Provider cache hits, cost and inference latency remain unmeasured."
        )
    parser = _Paragraph()
    parser.feed(body)
    text = " ".join("".join(parser.parts).split())
    if not text:
        suffix = "research note" if path.startswith("research/") else "documentation"
        text = f"{topic} — {PROJECT} {suffix}."
    if len(text) > 180:
        text = text[:177].rsplit(" ", 1)[0] + "..."
    return text


def _document_title(title: str, canonical: str) -> str:
    """Keep a useful topic prefix and the project suffix inside 60 characters."""
    suffix = f" | {PROJECT}"
    topic = title.removesuffix(suffix).strip()
    if canonical == SITE_URL:
        return f"{PROJECT} | Prompt caching documentation"
    candidate = topic + suffix
    if len(candidate) <= _TITLE_LIMIT:
        return candidate
    room = _TITLE_LIMIT - len(suffix) - 1  # one Unicode ellipsis
    words: list[str] = []
    used = 0
    for word in topic.split():
        extra = len(word) if not words else len(word) + 1
        if used + extra > room:
            break
        words.append(word)
        used += extra
    prefix = " ".join(words)
    if not prefix:
        prefix = topic[:room].rstrip()
    return prefix + "…" + suffix


def head_markup(title: str, body: str, *, page_path: str) -> str:
    """Return head-only metadata for a site-relative HTML path, not a docs/ path.

    Original research titles are retained; only the generic home title is improved.
    The caller owns charset, viewport, stylesheets and local script tags.
    """
    canonical = _canonical(page_path)
    suffix = f" | {PROJECT}"
    topic = title.removesuffix(suffix).strip()
    document_title = _document_title(title, canonical)
    description = _description(topic, body, page_path, canonical)
    names = {
        "description": description,
        "robots": "index, follow, max-image-preview:large",
        "twitter:card": "summary_large_image",
        "twitter:title": document_title,
        "twitter:description": description,
        "twitter:image": SITE_URL + "assets/social-card.png",
        "twitter:image:alt": SOCIAL_ALT,
    }
    properties = {
        "og:title": document_title,
        "og:description": description,
        "og:type": "website",
        "og:url": canonical,
        "og:site_name": PROJECT,
        "og:image": SITE_URL + "assets/social-card.png",
        "og:image:type": "image/png",
        "og:image:width": "1200",
        "og:image:height": "630",
        "og:image:alt": SOCIAL_ALT,
    }
    webpage: dict[str, object] = {
        "@type": "WebPage", "@id": canonical + "#webpage", "url": canonical,
        "name": document_title, "description": description,
        "isPartOf": {"@id": SITE_URL + "#website"},
        "about": {"@id": REPOSITORY_URL + "#source"},
    }
    graph: list[dict[str, object]] = [
        {"@type": "WebSite", "@id": SITE_URL + "#website", "url": SITE_URL,
         "name": PROJECT, "description": HOME_DESCRIPTION},
        {"@type": "SoftwareSourceCode", "@id": REPOSITORY_URL + "#source", "name": PROJECT,
         "codeRepository": REPOSITORY_URL, "programmingLanguage": "Python",
         "license": REPOSITORY_URL + "/blob/main/LICENSE"},
        webpage,
    ]
    if canonical != SITE_URL:
        webpage["breadcrumb"] = {"@id": canonical + "#breadcrumb"}
        graph.append({
            "@type": "BreadcrumbList", "@id": canonical + "#breadcrumb",
            "itemListElement": [
                {"@type": "ListItem", "position": 1, "name": "Overview", "item": SITE_URL},
                {"@type": "ListItem", "position": 2, "name": topic, "item": canonical},
            ],
        })
    structured = json.dumps({"@context": "https://schema.org", "@graph": graph},
                            ensure_ascii=True, separators=(",", ":"))
    # JSON escaping alone does not escape an HTML script end tag.
    for char, escaped in (("<", "\\u003c"), (">", "\\u003e"), ("&", "\\u0026")):
        structured = structured.replace(char, escaped)
    lines = [f"<title>{html.escape(document_title)}</title>",
             f'<link rel="canonical" href="{html.escape(canonical, quote=True)}">',
             f'<link rel="describedby" href="{SITE_URL}llms.txt" type="text/plain">']
    for attribute, values in (("name", names), ("property", properties)):
        lines.extend(f'<meta {attribute}="{key}" content="{html.escape(value, quote=True)}">'
                     for key, value in values.items())
    lines.append(f'<script type="application/ld+json">{structured}</script>')
    return "\n".join(lines)


def auxiliary_files(page_paths: Iterable[str]) -> dict[str, bytes]:
    """Return auxiliary output bytes; page_paths are generated site-relative paths.

    Only supplied HTML pages enter the sitemap; Markdown/JSON remain reader links.
    The project-path robots copy cannot set the origin-root crawler policy.
    """
    pages: set[str] = set()
    urls: set[str] = set()
    for path in page_paths:
        canonical = _canonical(path)
        if not path or path.endswith((".html", "/")):
            pages.add(path)
            urls.add(canonical)
    sitemap = ET.Element(f"{{{_SITEMAP_NS}}}urlset")
    for url in sorted(urls):
        entry = ET.SubElement(sitemap, f"{{{_SITEMAP_NS}}}url")
        ET.SubElement(entry, f"{{{_SITEMAP_NS}}}loc").text = url
    xml = ET.tostring(sitemap, encoding="utf-8", xml_declaration=True,
                      default_namespace=_SITEMAP_NS) + b"\n"
    robots = (
        "# Project-path copy; crawler policy belongs at the origin root:\n"
        "# https://sandeshbagmare.github.io/robots.txt\n"
        "# This project-path copy does not control the origin's crawler policy.\n"
        "User-agent: *\nAllow: /\n\n"
        f"Sitemap: {SITE_URL}sitemap.xml\n"
    )
    llms = [
        f"# {PROJECT}", "", "> " + HOME_DESCRIPTION, "",
        "This optional reader-discovery file links to the documentation and source. "
        "Guidance covers more techniques than the automatic transformer implements. "
        "Verify applicable provider-specific sources for each run; a static audit is "
        "not evidence of provider cache savings.", "",
        "## Documentation", "",
        f"- [Overview]({SITE_URL}): Audit, review, observation and independent quality checks.",
        f"- [Workflows]({SITE_URL}workflows.md): Procedures, inputs, outputs and limits.",
        f"- [Techniques]({SITE_URL}techniques.md): Technique catalogue, scope and evidence.",
        f"- [Claims]({SITE_URL}claims.md): Sourced claims, confidence, dates and limitations.",
        f"- [Research]({SITE_URL}research.md): Research index; investigation notes may be historical.",
    ]
    if _COVERAGE_PATH in pages:
        llms.append(f"- [Technique coverage and verification]({SITE_URL}{_COVERAGE_PATH}): "
                    "Dated implementation coverage and remaining work, distinct from historical notes.")
    if SITE_URL + "benchmarks/" in urls:
        llms.extend(["", "## Public-repository checks", "",
                     f"- [Benchmark methods and results]({SITE_URL}benchmarks/): "
                     "Agent-assisted changes and local request-boundary checks. Provider cache hits, "
                     "cost and inference latency remain unmeasured."])
    llms.extend(["", "## Source", "",
                 f"- [Repository]({REPOSITORY_URL}): Python package, plugin, tests and source evidence.",
                 f"- [MIT license]({REPOSITORY_URL}/blob/main/LICENSE): Project license.", ""])
    return {"docs/sitemap.xml": xml, "docs/robots.txt": robots.encode(),
            "docs/llms.txt": "\n".join(llms).encode(),
            "docs/assets/social-card.png": SOCIAL_CARD.read_bytes()}
