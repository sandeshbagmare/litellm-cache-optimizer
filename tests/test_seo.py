"""Metadata generation is factual, injection-safe, and limited to published pages."""
from __future__ import annotations

import importlib
import json
import struct
import xml.etree.ElementTree as ET
from html.parser import HTMLParser
from types import ModuleType

import pytest

BASE = "https://sandeshbagmare.github.io/litellm-cache-optimizer/"
REPOSITORY = "https://github.com/sandeshbagmare/litellm-cache-optimizer"


class Head(HTMLParser):
    def __init__(self, source: str) -> None:
        super().__init__()
        self.nodes: list[tuple[str, dict[str, str | None]]] = []
        self.title = ""
        self.json_ld = ""
        self.region = ""
        self.feed(source)

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.nodes.append((tag, values))
        if tag == "title":
            self.region = "title"
        elif tag == "script" and values.get("type") == "application/ld+json":
            self.region = "json_ld"

    def handle_endtag(self, tag: str) -> None:
        if tag in {"title", "script"}:
            self.region = ""

    def handle_data(self, data: str) -> None:
        if self.region == "title":
            self.title += data
        elif self.region == "json_ld":
            self.json_ld += data

    def value(self, key: str) -> str:
        matches = [attrs.get("content") or "" for tag, attrs in self.nodes
                   if tag == "meta" and (attrs.get("name") == key or attrs.get("property") == key)]
        assert len(matches) == 1, f"Expected one {key} tag, found {len(matches)}"
        return matches[0]

    def canonical(self) -> str:
        matches = [attrs.get("href") or "" for tag, attrs in self.nodes
                   if tag == "link" and attrs.get("rel") == "canonical"]
        assert len(matches) == 1
        return matches[0]


@pytest.fixture
def seo() -> ModuleType:
    try:
        return importlib.import_module("maintainer.seo")
    except ModuleNotFoundError as exc:
        if exc.name != "maintainer.seo":
            raise
        pytest.fail("SEO metadata helper has not been implemented")


@pytest.mark.parametrize("path, expected", [
    ("", BASE),
    ("index.html", BASE),
    ("research/R01-anthropic.html", BASE + "research/R01-anthropic.html"),
    ("benchmarks/index.html", BASE + "benchmarks/"),
])
def test_canonical_urls_preserve_case_and_collapse_index_aliases(
    seo: ModuleType, path: str, expected: str,
) -> None:
    head = Head(seo.head_markup("Source title", "<p>Original description.</p>", page_path=path))
    assert head.canonical() == expected
    assert head.value("og:url") == expected


def test_home_metadata_describes_the_actual_workflow(seo: ModuleType) -> None:
    head = Head(seo.head_markup("Guide", "<p>Source content stays unchanged.</p>",
                                page_path="index.html"))
    assert head.title == "LiteLLM Cache Optimizer | Prompt caching documentation"
    assert head.value("description") == (
        "A local audit, review and observation workflow with scoped source evidence, "
        "reversible changes and independent quality checks."
    )
    assert "automatically" not in head.value("description").lower()
    assert head.value("og:title") == head.title
    assert head.value("twitter:title") == head.title
    assert head.value("robots") == "index, follow, max-image-preview:large"
    assert head.value("og:type") == "website"
    assert head.value("og:site_name") == "LiteLLM Cache Optimizer"
    assert head.value("twitter:card") == "summary_large_image"
    assert head.value("og:image") == BASE + "assets/social-card.png"
    assert head.value("twitter:image") == BASE + "assets/social-card.png"
    assert head.value("og:image:width") == "1200"
    assert head.value("og:image:height") == "630"
    assert head.value("og:image:type") == "image/png"
    assert "Optimize reuse. Preserve behavior." in head.value("og:image:alt")
    assert head.value("twitter:image:alt") == head.value("og:image:alt")
    assert sum(tag == "title" for tag, _ in head.nodes) == 1


def test_research_title_is_preserved_without_a_duplicate_project_suffix(seo: ModuleType) -> None:
    title = "R01: Anthropic source review | LiteLLM Cache Optimizer"
    head = Head(seo.head_markup(title, "<pre># Stored investigation</pre>",
                                page_path="research/R01-anthropic.html"))
    assert head.title == title
    assert "R01: Anthropic source review" in head.value("description")
    assert "research note" in head.value("description").lower()
    assert "current" not in head.value("description").lower()


@pytest.mark.parametrize("title, expected", [
    ("R01 Anthropic", "R01 Anthropic | LiteLLM Cache Optimizer"),
    ("R01 Anthropic | LiteLLM Cache Optimizer",
     "R01 Anthropic | LiteLLM Cache Optimizer"),
    ("F03 Final callback gateway and batch transport review",
     "F03 Final callback gateway and… | LiteLLM Cache Optimizer"),
    ("R22 Observability privacy threat model and trusted local boundaries",
     "R22 Observability privacy threat… | LiteLLM Cache Optimizer"),
])
def test_metadata_title_keeps_whole_topic_words_and_id_within_the_project_budget(
    seo: ModuleType, title: str, expected: str,
) -> None:
    head = Head(seo.head_markup(title, "<p>Original source prose.</p>",
                                page_path="research/R01-anthropic.html"))
    assert head.title == expected
    assert len(head.title) <= 60
    assert head.value("og:title") == expected
    assert head.value("twitter:title") == expected
    assert head.canonical() == BASE + "research/R01-anthropic.html"
    webpage = next(node for node in json.loads(head.json_ld)["@graph"]
                   if node["@type"] == "WebPage")
    assert webpage["name"] == expected


def test_dated_coverage_is_not_mislabelled_as_a_historical_research_note(seo: ModuleType) -> None:
    head = Head(seo.head_markup(
        "All 28 techniques: coverage, verification and remaining work",
        "<h2>Coverage</h2><p>Implemented, partial and guidance-only capabilities are separate.</p>",
        page_path="research/V01-user-verification-2026-11-29.html",
    ))
    assert "Implemented, partial and guidance-only" in head.value("description")
    assert "historical" not in head.value("description").lower()


def test_summary_comes_from_visible_content_not_a_collapsed_section(seo: ModuleType) -> None:
    head = Head(seo.head_markup(
        "Research note", "<details><summary>Evidence</summary><p>Hidden evidence detail.</p></details>"
        "<p>Visible page summary.</p>", page_path="research/R00.html",
    ))
    assert head.value("description") == "Visible page summary."


def test_benchmark_description_does_not_promote_local_bytes_into_provider_savings(
    seo: ModuleType,
) -> None:
    head = Head(seo.head_markup("Five public repository checks", "<p>Local request checks.</p>",
                                page_path="benchmarks/index.html"))
    assert "unmeasured" in head.value("description")
    assert "Provider cache hits" in head.value("description")
    assert "savings" not in head.value("description").lower()


def test_head_escapes_title_attributes_and_json_ld_script_termination(seo: ModuleType) -> None:
    title = '\" onload=\"alert(1)\"><script>evil()</script>&'
    body = '<p>Readable &amp; accurate \"text\" &lt;/script&gt;&lt;script&gt;bad()&lt;/script&gt;.</p>'
    markup = seo.head_markup(title, body, page_path="research/security.html")
    head = Head(markup)
    assert head.title == '"… | LiteLLM Cache Optimizer'
    assert len(head.title) <= 60
    assert [(tag, attrs.get("type")) for tag, attrs in head.nodes if tag == "script"] == [
        ("script", "application/ld+json")
    ]
    assert all("onload" not in attrs for _, attrs in head.nodes)
    graph = json.loads(head.json_ld)["@graph"]
    webpage = next(node for node in graph if node["@type"] == "WebPage")
    assert webpage["name"] == head.title
    assert webpage["description"] == head.value("description")
    assert "</script" not in head.json_ld.lower()
    assert "\\u003c" in head.json_ld


def test_schema_names_only_observed_project_facts_and_real_navigation(seo: ModuleType) -> None:
    head = Head(seo.head_markup("R01 review", "<p>A bounded source review.</p>",
                                page_path="research/R01.html"))
    data = json.loads(head.json_ld)
    assert data["@context"] == "https://schema.org"
    nodes = {node["@type"]: node for node in data["@graph"]}
    assert set(nodes) == {"WebSite", "WebPage", "SoftwareSourceCode", "BreadcrumbList"}
    assert nodes["WebPage"]["url"] == BASE + "research/R01.html"
    assert nodes["WebSite"]["url"] == BASE
    assert nodes["SoftwareSourceCode"]["codeRepository"] == REPOSITORY
    assert nodes["SoftwareSourceCode"]["programmingLanguage"] == "Python"
    assert nodes["SoftwareSourceCode"]["license"] == REPOSITORY + "/blob/main/LICENSE"
    assert nodes["BreadcrumbList"]["itemListElement"] == [
        {"@type": "ListItem", "position": 1, "name": "Overview", "item": BASE},
        {"@type": "ListItem", "position": 2, "name": "R01 review", "item": BASE + "research/R01.html"},
    ]
    serialized = json.dumps(data)
    for unsupported in ("dateModified", "datePublished", "author", "publisher", "ratingValue",
                        "Offer", "FAQPage", "HowTo", "VideoObject"):
        assert unsupported not in serialized
    home = json.loads(Head(seo.head_markup("Guide", "", page_path="index.html")).json_ld)
    assert "BreadcrumbList" not in {node["@type"] for node in home["@graph"]}


@pytest.mark.parametrize("path", [
    "https://example.com/page.html", "//example.com/page.html", "/outside.html",
    "../outside.html", "research/../index.html", "./index.html", "research//note.html",
    "research/%2e%2e/index.html", "research/%252e%252e/index.html", "index.html?x=1",
    "index.html?", "index.html#part", "index.html#", "research\\note.html",
    "research/\nnote.html", " research/note.html", "research/note.html ",
])
def test_unsafe_or_ambiguous_site_paths_fail_closed(seo: ModuleType, path: str) -> None:
    with pytest.raises(ValueError, match="site-relative"):
        seo.head_markup("Fixture", "", page_path=path)
    with pytest.raises(ValueError, match="site-relative"):
        seo.auxiliary_files([path])


def test_sitemap_contains_only_deduplicated_published_canonicals(seo: ModuleType) -> None:
    files = seo.auxiliary_files(iter([
        "index.html", "", "research/R01.html", "research/R01.html", "benchmarks/index.html",
        "workflows.md", "results.json", "styles.css",
    ]))
    sitemap = ET.fromstring(files["docs/sitemap.xml"])
    ns = {"sm": "http://www.sitemaps.org/schemas/sitemap/0.9"}
    assert sitemap.tag == "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset"
    assert [node.text for node in sitemap.findall("sm:url/sm:loc", ns)] == [
        BASE, BASE + "benchmarks/", BASE + "research/R01.html",
    ]
    assert {node.tag for node in sitemap.iter()} == {
        "{http://www.sitemaps.org/schemas/sitemap/0.9}urlset",
        "{http://www.sitemaps.org/schemas/sitemap/0.9}url",
        "{http://www.sitemaps.org/schemas/sitemap/0.9}loc",
    }
    assert set(files) == {"docs/sitemap.xml", "docs/robots.txt", "docs/llms.txt",
                          "docs/assets/social-card.png"}


def test_reader_discovery_includes_only_available_optional_pages(seo: ModuleType) -> None:
    absent = seo.auxiliary_files(["index.html"])["docs/llms.txt"].decode()
    present = seo.auxiliary_files([
        "index.html", "research/V01-user-verification-2026-11-29.html", "benchmarks/index.html",
    ])["docs/llms.txt"].decode()
    for path in ("workflows.md", "techniques.md", "claims.md", "research.md"):
        assert BASE + path in absent
    assert "benchmarks/" not in absent
    assert "V01-user-verification" not in absent
    assert BASE + "benchmarks/" in present
    assert BASE + "research/V01-user-verification-2026-11-29.html" in present
    assert "unmeasured" in present
    assert "historical" in present
    assert "guidance" in present.lower()


def test_project_robots_does_not_claim_control_of_the_origin_policy(seo: ModuleType) -> None:
    robots = seo.auxiliary_files(["index.html"])["docs/robots.txt"].decode()
    assert "https://sandeshbagmare.github.io/robots.txt" in robots
    assert "project-path copy" in robots.lower()
    assert "User-agent: *\nAllow: /\n" in robots
    assert "Sitemap: " + BASE + "sitemap.xml" in robots
    assert "Disallow" not in robots
    assert "GPTBot" not in robots


def test_social_preview_is_a_real_small_png_with_the_declared_dimensions(seo: ModuleType) -> None:
    image = seo.auxiliary_files(["index.html"])["docs/assets/social-card.png"]
    assert image.startswith(b"\x89PNG\r\n\x1a\n")
    assert struct.unpack(">II", image[16:24]) == (1200, 630)
    assert len(image) < 100_000
