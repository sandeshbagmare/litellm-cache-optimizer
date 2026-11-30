"""Documentation layout preserves source content and uses real navigation targets."""
from __future__ import annotations

import hashlib
import json
import re
import shutil
import subprocess
from html.parser import HTMLParser
from pathlib import Path

import pytest

from maintainer import generate

ROOT = Path(__file__).resolve().parents[1]


class Frame(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.stack: list[tuple[str, str]] = []
        self.nodes: list[tuple[str, dict[str, str | None]]] = []
        self.links: list[tuple[str, str]] = []
        self.headings: list[tuple[str, str | None]] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        values = dict(attrs)
        self.nodes.append((tag, values))
        if tag == "a":
            region = next((value for _, value in reversed(self.stack)
                           if value in {"docs-navigation", "docs-toc"}), "")
            self.links.append((region, values.get("href") or ""))
        if re.fullmatch(r"h[1-6]", tag):
            self.headings.append((tag, values.get("id")))
        if tag not in {"meta", "link", "br", "hr", "input", "img"}:
            self.stack.append((tag, values.get("id") or ""))

    def handle_endtag(self, tag: str) -> None:
        for index in range(len(self.stack) - 1, -1, -1):
            if self.stack[index][0] == tag:
                del self.stack[index:]
                break


def test_documentation_shell_preserves_the_exact_article_and_original_navigation() -> None:
    body = ('<section id="intro"><h2>Introduction &amp; boundaries</h2>'
            '<p>Keep every original word.</p><pre><code>  x = "&lt;tag&gt;"\n\n'
            'print(x)  </code></pre><table><tr><th>Exact</th></tr>'
            '<tr><td>unchanged</td></tr></table></section>')
    page = generate._page("Fixture", body, as_of="2026-11-29")
    frame = Frame()
    frame.feed(page)
    assert any(tag == "nav" and attrs.get("id") == "docs-navigation"
               for tag, attrs in frame.nodes)
    assert any(tag == "aside" and attrs.get("id") == "docs-toc"
               for tag, attrs in frame.nodes)
    main = re.search(r'<main\b[^>]*>(.*?)</main>', page, re.S)
    assert main and main.group(1) == body
    for target in ("index.html", "index.html#workflows", "index.html#techniques",
                   "index.html#claims", "index.html#research"):
        assert ("docs-navigation", target) in frame.links
    assert ("docs-toc", "#intro") in frame.links
    assert "Optimize reuse. Preserve behavior." in page
    assert "Stored knowledge as-of 2026-11-29." in page
    assert page.index('id="docs-toc"') < page.index("<main")


def test_local_toc_uses_existing_headings_not_hidden_card_or_code_markup() -> None:
    body = ('<section id="intro"><h2>Safe &lt;script&gt; heading</h2>'
            '<details><summary>Original card</summary><h3 id="nested">Hidden heading</h3>'
            '</details><pre>&lt;h2 id="fake"&gt;literal&lt;/h2&gt;</pre></section>')
    page = generate._page("Research", body, as_of="2026-11-29", prefix="../")
    frame = Frame()
    frame.feed(page)
    assert [(region, href) for region, href in frame.links if region == "docs-toc"] == [
        ("docs-toc", "#intro")
    ]
    assert '<script> heading' not in page
    assert any(tag == "script" and attrs.get("src") == "../site.js"
               and "defer" in attrs for tag, attrs in frame.nodes)
    assert any(tag == "link" and attrs.get("href") == "../styles.css"
               for tag, attrs in frame.nodes)
    toggle = next(attrs for tag, attrs in frame.nodes
                  if tag == "button" and attrs.get("id") == "docs-menu-toggle")
    assert toggle["aria-controls"] == "docs-navigation"
    assert toggle["aria-expanded"] == "false"
    assert toggle.get("aria-label")


@pytest.mark.parametrize("source, expected", [
    ("# First\n\n## Second", ["h3", "h4"]),
    ("### First\n\n#### Second", ["h3", "h4"]),
])
def test_content_cards_keep_words_and_ids_with_a_continuous_heading_outline(
    source: str, expected: list[str],
) -> None:
    body = generate._details("Card", source + "\n\n```html\n<h4>literal</h4>\n```")
    frame = Frame()
    frame.feed(body)
    assert [tag for tag, _ in frame.headings] == expected
    assert [identifier for _, identifier in frame.headings] == ["card-first", "card-second"]
    assert "&lt;h4&gt;literal&lt;/h4&gt;" in body


@pytest.fixture
def benchmark_source(tmp_path: Path) -> Path:
    shutil.copytree(ROOT / "knowledge", tmp_path / "knowledge")
    shutil.copyfile(ROOT / "LICENSE", tmp_path / "LICENSE")
    return tmp_path


BENCHMARK_REPORT = (
    b"# Five repository fixture results\r\n\r\n"
    b"Keep every fixture word, including **scope**.\r\n\r\n"
    b"[Case one](cases/smolagents/REPORT.md).\r\n\r\n"
    b"## Measured results\r\n\r\n"
    b"| Case | Before | After |\r\n| --- | --- | --- |\r\n| Fixture | 8 | 3 |\r\n\r\n"
    b"### Boundary detail\r\n\r\n```python\r\n  value = 3\r\n\r\nprint(value)  \r\n```\r\n\r\n"
    b"[Machine results](results.json) and [complete source](report.md).\r\n"
)
CASE_IDS = ("smolagents", "aider", "openmanus", "agno", "mini-swe-agent")


def ready_benchmark(source: Path) -> tuple[bytes, dict[str, bytes]]:
    directory = source / "benchmarks/public-repos"
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "validate.py").write_bytes(
        (ROOT / "benchmarks/public-repos/validate.py").read_bytes()
    )
    cases: list[dict[str, object]] = []
    reports: dict[str, bytes] = {}
    for index, identifier in enumerate(CASE_IDS):
        case_dir = directory / "cases" / identifier
        case_dir.mkdir(parents=True)
        report = f"# {identifier} fixture evidence\n\nOne exact report.\n".encode()
        result = json.dumps({"case": identifier, "baseline": {"bytes": 8},
                             "candidate": {"bytes": 3}}, indent=2).encode()
        review = f"Independent offline review for {identifier}.\n".encode()
        (case_dir / "REPORT.md").write_bytes(report)
        (case_dir / "results.json").write_bytes(result)
        (case_dir / "review.md").write_bytes(review)
        result_path = f"benchmarks/public-repos/cases/{identifier}/results.json"
        review_path = f"benchmarks/public-repos/cases/{identifier}/review.md"
        cases.append({
            "id": identifier, "repository_url": f"https://github.com/example/{identifier}",
            "commit": f"{index + 1:040x}", "license": "MIT", "source_result_path": result_path,
            "change_summary": "Fixture-only static request construction edit.",
            "execution_boundary": "Offline independent source fixture.",
            "automatic_cli_application": False,
            "metrics": [{"name": "prepared-request-bytes", "unit": "bytes",
                         "baseline": 8, "candidate": 3, "method": "fixture source length",
                         "source_paths": {
                             "baseline": ["baseline", "bytes"],
                             "candidate": ["candidate", "bytes"]}}],
            "cacheopt_audit": {"status": "fixture"},
            "final_test_runs": [{"role": "independent", "command": "fixture check",
                                 "scope": "case fixture", "passed": 1, "failed": 0,
                                 "errors": 0, "skipped": 0}],
            "independent_review": {"offline_checks_passed": True,
                                   "summary": "Independent fixture review.",
                                   "report_path": review_path},
            "unmeasured": {key: None for key in (
                "cache_hit_rate", "cached_tokens", "cache_write_tokens", "cost_change_usd",
                "latency_change_ms", "model_answer_quality_change")},
            "sources": [{"url": f"https://github.com/example/{identifier}",
                         "retrieved_at": "2026-11-29", "confidence": "high",
                         "claim": "Fixture source identity."}],
            "limitations": ["Fixture only; not an observed repository result."],
            "public_evidence": [
                {"path": result_path, "sha256": hashlib.sha256(result).hexdigest()},
                {"path": review_path, "sha256": hashlib.sha256(review).hexdigest()}],
        })
        reports[f"docs/benchmarks/cases/{identifier}/REPORT.md"] = report
    payload = (json.dumps({"schema_version": 1, "as_of": "2026-11-29",
                           "benchmark_kind": "offline_request_boundary",
                           "external_provider_calls": 0, "cases": cases}, indent=2) + "\n").encode()
    (directory / "results.json").write_bytes(payload)
    (directory / "REPORT.md").write_bytes(BENCHMARK_REPORT)
    return payload, reports


@pytest.mark.parametrize("prefix", ["", "../"])
def test_optional_benchmark_link_preserves_old_article_and_primary_links(prefix: str) -> None:
    body = '<section id="start"><h2>Exact heading</h2><p>  Original &amp; exact. </p></section>'
    page = generate._page("Original", body, as_of="2026-11-29", prefix=prefix,
                          has_benchmarks=True)
    original = generate._page("Original", body, as_of="2026-11-29", prefix=prefix)
    new_link = (f'<a href="{prefix}benchmarks/index.html" data-docs-chrome>Benchmarks</a>')
    assert page.replace(new_link, "") == original
    main = re.search(r'<main\b[^>]*>(.*?)</main>', page, re.S)
    assert main and main.group(1) == body


def test_benchmark_page_has_its_own_current_link_and_topic_title() -> None:
    page = generate._page("Five repository results", '<h2 id="results">Results</h2>',
                          as_of="2026-11-29", prefix="../", has_benchmarks=True,
                          page_kind="benchmarks")
    frame = Frame()
    frame.feed(page)
    current = [attrs for tag, attrs in frame.nodes if tag == "a" and "aria-current" in attrs]
    assert len(current) == 1
    assert current[0]["href"] == "../benchmarks/index.html"
    assert "data-docs-chrome" in current[0]
    assert '<h1>Five repository results</h1>' in page
    assert "Optimize reuse. Preserve behavior." not in page
    assert '<p class="intro">' not in page
    assert any(tag == "nav" and attrs.get("data-page-kind") == "benchmarks"
               for tag, attrs in frame.nodes)
    assert ("docs-toc", "#results") in frame.links


def test_report_heading_offset_does_not_change_existing_markdown_defaults() -> None:
    assert generate._markdown("## Results") == '<h3 id="results">Results</h3>'
    assert generate._markdown("## Results", heading_offset=0) == '<h2 id="results">Results</h2>'


def test_results_without_report_never_publish_benchmark_page_or_link(
    benchmark_source: Path,
) -> None:
    baseline = generate.generated_files(benchmark_source)
    directory = benchmark_source / "benchmarks/public-repos"
    directory.mkdir(parents=True)
    (directory / "results.json").write_bytes(b"unfinished JSON")
    assert generate.generated_files(benchmark_source) == baseline
    assert not any(path.startswith("docs/benchmarks/") for path in baseline)


@pytest.mark.parametrize("payload", [None, b"not JSON", b"[]", b"{}",
                                      b'{"schema_version":1,"cases":[]}',
                                      b'{"schema_version":1,"cases":[{}, {}, {}, {}, {"x":NaN}]}'])
def test_report_without_valid_complete_results_fails_before_output(
    benchmark_source: Path, tmp_path: Path, payload: bytes | None,
) -> None:
    directory = benchmark_source / "benchmarks/public-repos"
    directory.mkdir(parents=True)
    (directory / "REPORT.md").write_bytes(BENCHMARK_REPORT)
    if payload is not None:
        (directory / "results.json").write_bytes(payload)
    output = tmp_path / "output"
    with pytest.raises(ValueError):
        generate.generate(benchmark_source, output=output)
    assert not output.exists()


def test_ready_report_preserves_all_old_articles_and_mirrors_exact_source_bytes(
    benchmark_source: Path,
) -> None:
    baseline = generate.generated_files(benchmark_source)
    expected_results, expected_reports = ready_benchmark(benchmark_source)
    files = generate.generated_files(benchmark_source)
    assert set(files) - set(baseline) == {
        "docs/benchmarks/index.html", "docs/benchmarks/results.json", "docs/benchmarks/report.md",
    } | set(expected_reports)
    assert files["docs/benchmarks/results.json"] == expected_results
    assert files["docs/benchmarks/report.md"] == BENCHMARK_REPORT
    for path, raw in expected_reports.items():
        assert files[path] == raw
    page = files["docs/benchmarks/index.html"].decode("utf-8")
    frame = Frame()
    frame.feed(page)
    assert frame.headings == [("h1", None), ("h2", "measured-results"),
                              ("h3", "boundary-detail")]
    assert '<h1>Five repository fixture results</h1>' in page
    assert '<strong>scope</strong>' in page
    assert '<pre><code>  value = 3\n\nprint(value)  </code></pre>' in page
    assert '<div class="table-scroll"><table>' in page
    assert 'href="results.json"' in page and 'href="report.md"' in page
    assert 'href="cases/smolagents/REPORT.md"' in page
    for path, previous in baseline.items():
            if path in {"docs/sitemap.xml", "docs/llms.txt"}:
                continue
            if path.endswith(".html"):
                old_article = re.search(rb'<main\b[^>]*>(.*?)</main>', previous, re.S)
                new_article = re.search(rb'<main\b[^>]*>(.*?)</main>', files[path], re.S)
                assert old_article and new_article and old_article.group(1) == new_article.group(1)
                prefix = "../" if path.startswith(("docs/research/", "docs/deep-dive/")) else ""
                link = (f'<a href="{prefix}benchmarks/index.html" data-docs-chrome>Benchmarks</a>'
                        .encode())
                assert files[path].replace(link, b"") == previous
            else:
                assert files[path] == previous


def test_mobile_menu_keeps_focus_transitions_inside_the_navigation_open() -> None:
    node = shutil.which("node")
    if node is None:
        pytest.skip("Node is required to execute the documentation menu regression")
    script = r"""
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');
(async () => {
  const handlers = {};
  const attributes = { 'aria-expanded': 'false' };
  const inside = {};
  let opened = false;
  const button = {
    addEventListener: (name, callback) => { handlers['button:' + name] = callback; },
    getAttribute: name => attributes[name],
    setAttribute: (name, value) => { attributes[name] = value; },
    focus: () => {},
  };
  const navigation = {
    addEventListener: (name, callback) => { handlers['nav:' + name] = callback; },
    querySelector: () => ({ focus: () => {} }),
    contains: target => target === inside,
    dataset: { pageKind: 'research' },
  };
  const backdrop = { addEventListener: () => {} };
  const document = {
    getElementById: id => ({ 'docs-menu-toggle': button, 'docs-navigation': navigation,
                            'docs-backdrop': backdrop })[id],
    querySelector: () => null, querySelectorAll: () => [], addEventListener: () => {},
    documentElement: { classList: { add: () => {} } },
    body: { classList: { toggle: (name, value) => { opened = value; } } },
    activeElement: {},
  };
  vm.runInNewContext(fs.readFileSync(process.argv[1], 'utf8'), { document, queueMicrotask,
    window: { matchMedia: query => ({ matches: query.startsWith('(max-width'),
                                     addEventListener: () => {} }), addEventListener: () => {} } });
  handlers['button:click']();
  assert.equal(opened, true);
  // Browser focusout precedes activeElement settling on the next sidebar link.
  handlers['nav:focusout']({ relatedTarget: inside });
  await Promise.resolve();
  assert.equal(opened, true, 'Moving to another sidebar link must not hide the click target');
  handlers['nav:focusout']({ relatedTarget: button });
  await Promise.resolve();
  assert.equal(opened, true, 'The menu toggle retains control while the menu is open');
  handlers['nav:focusout']({ relatedTarget: {} });
  await Promise.resolve();
  assert.equal(opened, false, 'Moving focus outside the menu closes it');
})().catch(error => { console.error(error); process.exitCode = 1; });
"""
    result = subprocess.run(
        [node, "-e", script, str(ROOT / "maintainer/site.js")],
        capture_output=True, text=True, check=False,
    )
    assert result.returncode == 0, result.stderr
