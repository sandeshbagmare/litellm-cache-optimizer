"""Reviewed source notes become navigable pages without changing their evidence."""

from __future__ import annotations

import hashlib
import json
import re
import shutil
from pathlib import Path

import pytest

from maintainer.generate import _deep_dive_html, generated_files

ROOT = Path(__file__).resolve().parents[1]


@pytest.fixture
def source(tmp_path: Path) -> Path:
    root = tmp_path / "source"
    shutil.copytree(ROOT / "knowledge", root / "knowledge", ignore=shutil.ignore_patterns("deep-dive"))
    shutil.copyfile(ROOT / "LICENSE", root / "LICENSE")
    directory = root / "knowledge/deep-dive"
    directory.mkdir()
    notes = {
        "first": "# First source review\n\nRetrieved 2026-11-29. Source inspection only.\n\n"
        "## Evidence\n\n[Second note](second.md#evidence), "
        "[provider note](../notes/R01-anthropic.md), "
        "[local implementation](../../src/cacheopt/gateway.py#L187-L202).\n\n"
        "| Boundary | Result |\n| --- | --- |\n| Provider hits | Unmeasured |\n",
        "second": "# Second source review\n\nRetrieved 2026-11-29.\n\n## Evidence\n\n"
        "[Primary source](https://example.org/spec). No provider calls.\n",
    }
    manifest = {"schema_version": 1, "notes": []}
    for slug, text in notes.items():
        (directory / f"{slug}.md").write_text(text, encoding="utf-8")
        manifest["notes"].append({
            "slug": slug, "sha256": hashlib.sha256(text.encode()).hexdigest(),
            "reviewer": "independent-fixture-review", "reviewed_at": "2026-11-29",
        })
    (directory / "manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    return root


def test_reviewed_notes_render_tables_and_resolve_public_navigation(source: Path) -> None:
    files = generated_files(source)
    first = files["docs/deep-dive/first.html"].decode()
    assert '<h2 id="first-source-review">First source review</h2>' in first.split('<main id="main">')[1]
    assert '<div class="table-scroll"><table class="deep-dive-table">' in first
    assert 'href="second.html#evidence"' in first
    assert 'href="../research/R01-anthropic.html"' in first
    assert 'href="https://github.com/sandeshbagmare/litellm-cache-optimizer/blob/main/src/cacheopt/gateway.py#L187-L202"' in first
    assert 'href="first.html"' in files["docs/deep-dive/index.html"].decode()
    assert 'href="deep-dive/index.html"' in files["docs/index.html"].decode()
    assert "deep-dive/first.html" in files["docs/sitemap.xml"].decode()


def test_source_edit_after_review_blocks_publication(source: Path) -> None:
    note = source / "knowledge/deep-dive/first.md"
    note.write_text(note.read_text(encoding="utf-8") + "\nUnreviewed change.\n", encoding="utf-8")
    with pytest.raises(ValueError, match="review.*digest|digest.*review"):
        generated_files(source)


def test_unreviewed_note_is_not_exported(source: Path) -> None:
    (source / "knowledge/deep-dive/private-draft.md").write_text("# Draft\n", encoding="utf-8")
    assert "docs/deep-dive/private-draft.html" not in generated_files(source)


@pytest.mark.parametrize("target", [
    "/home/PRIVATE_CANARY/file.md", "../../../../PRIVATE_CANARY/file.md",
    "%2Fhome/PRIVATE_CANARY/file.md", "C:\\Users\\PRIVATE_CANARY\\file.md",
    "../../_research/PRIVATE_CANARY/file.md", "../../research/sources/PRIVATE_CANARY/file.md",
    "../../artifacts/PRIVATE_CANARY/evidence.json",
])
def test_local_private_paths_cannot_be_laundered_into_public_links(target: str) -> None:
    with pytest.raises(ValueError, match="local.*link"):
        _deep_dive_html(f"[Private source]({target})")


@pytest.mark.parametrize("reviewer", [True, ["reviewer"], {"reviewer": "actor"}, "   "])
def test_review_actor_requires_a_nonblank_name(source: Path, reviewer: object) -> None:
    path = source / "knowledge/deep-dive/manifest.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["notes"][0]["reviewer"] = reviewer
    path.write_text(json.dumps(data), encoding="utf-8")
    with pytest.raises(ValueError, match="review metadata"):
        generated_files(source)


def test_shared_navigation_exposes_reviewed_notes_on_every_page(source: Path) -> None:
    files = generated_files(source)
    for path, payload in files.items():
        if not path.endswith(".html"):
            continue
        page = payload.decode()
        navigation = re.search(r'<nav id="docs-navigation".*?</nav>', page, re.S)
        assert navigation, path
        prefix = "" if path == "docs/index.html" else "../"
        assert f'href="{prefix}deep-dive/index.html"' in navigation.group(), path
        assert "Agent &amp; IDE caching" in navigation.group(), path
        for slug in ("first", "second"):
            assert f'href="{prefix}deep-dive/{slug}.html"' in navigation.group(), path
    for path in ("docs/deep-dive/index.html", "docs/deep-dive/first.html"):
        page = files[path].decode()
        assert 'data-page-kind="deep-dive"' in page
        assert ('href="../deep-dive/index.html" data-docs-chrome '
                'aria-current="location"') in page


def test_published_tool_reviews_are_directly_reachable_from_the_sidebar() -> None:
    files = generated_files(ROOT)
    tools = ("opencode", "cline", "codex-cli", "continue", "roo-code", "kilo",
             "aider", "goose", "gemini-cli", "crush", "openhands")
    for path in ("docs/index.html", "docs/deep-dive/opencode.html",
                 "docs/benchmarks/index.html"):
        page = files[path].decode()
        navigation = re.search(r'<nav id="docs-navigation".*?</nav>', page, re.S)
        assert navigation, path
        prefix = "" if path == "docs/index.html" else "../"
        for slug in tools:
            assert f'href="{prefix}deep-dive/{slug}.html"' in navigation.group(), (path, slug)


def test_deep_dive_index_groups_tool_reviews_apart_from_supporting_guides() -> None:
    page = generated_files(ROOT)["docs/deep-dive/index.html"].decode()
    start = page.index('<h3 id="coding-agents-and-ides">')
    end = page.index('<h3 id="comparisons-and-guides">')
    tools = page[start:end]
    assert "Coding agents &amp; IDEs" in tools
    for slug in ("opencode", "cline", "codex-cli", "continue", "roo-code", "kilo"):
        assert f'href="{slug}.html"' in tools
    assert 'href="cross-cutting.html"' in page[end:]
