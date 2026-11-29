"""Generated artifacts must remain complete, portable and reproducible."""

from __future__ import annotations

import hashlib
import importlib
import json
import re
import shutil
from html.parser import HTMLParser
from pathlib import Path
from types import ModuleType

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Independent acceptance inventory: never derive this list from the generator or registry.
REQUIRED = {
    "T_STATIC_PREFIX", "T_EXPLICIT_BOUNDARIES", "T_TTL_ECONOMICS", "T_KEYS",
    "T_OBJECT_CACHES", "T_USAGE_NORMALIZATION", "T_CALLBACK_OBSERVER",
    "T_STREAM_OBSERVATION", "T_RESPONSE_SEPARATION", "T_PREFIX_REGRESSION",
    "T_BASELINES", "T_QUALITY", "T_MEASUREMENT", "T_WRAPPERS", "T_APPEND_ONLY",
    "T_VOLATILITY_LAYERS", "T_STABLE_TOOLS", "T_SERIALIZATION", "T_COMPACTION",
    "T_RETRIES_FALLBACKS", "T_TENANT_PRIVACY", "T_ALERTS", "T_RUNTIME_REFRESH",
    "T_NATIVE_PRESENCE", "T_BATCH_COVERAGE", "T_BENCHMARK_ISOLATION",
    "T_RAG_ORDERING_REVIEW", "T_SAFE_TRANSFORMATION",
}


def generator() -> ModuleType:
    try:
        return importlib.import_module("maintainer.generate")
    except ModuleNotFoundError:
        pytest.fail("generated artifact builder has not been implemented")


@pytest.fixture
def source(tmp_path: Path) -> Path:
    path = tmp_path / "source"
    shutil.copytree(ROOT / "knowledge", path / "knowledge")
    shutil.copyfile(ROOT / "LICENSE", path / "LICENSE")
    return path


def test_generate_builds_standalone_manifests_and_full_evidence(source: Path, tmp_path: Path) -> None:
    output = tmp_path / "output"
    result = generator().generate(source, output=output)
    assert result["ok"] is True
    assert generator().validate_generated(source, output=output) == []
    portable = json.loads((output / "plugin/plugin.json").read_text(encoding="utf-8"))
    assert portable["$schema"] == "https://agent-plugins.org/schemas/1.0.0/plugin.schema.json"
    assert set(portable) <= {"$schema", "name", "version", "description"}
    assert json.loads((output / "plugin/.claude-plugin/plugin.json").read_text())["name"]
    assert (output / "plugin/LICENSE").read_bytes() == (source / "LICENSE").read_bytes()
    original = json.loads((source / "knowledge/claims.json").read_text(encoding="utf-8"))
    copied = json.loads((output / "plugin/references/claims.json").read_text(encoding="utf-8"))
    assert copied == original
    coverage = json.loads((output / "plugin/conformance.json").read_text())
    assert set(coverage["techniques"]) == REQUIRED
    assert len(coverage["claims"]) == 58
    for entry in coverage["techniques"].values():
        assert entry["skills"] and entry["docs"] and entry["verification_cases"]
    for note in (source / "knowledge/notes").glob("*.md"):
        assert (output / "docs/research" / note.name).read_bytes() == note.read_text(
            encoding="utf-8"
        ).encode("utf-8")


def test_check_detects_drift_without_repairing_it(source: Path, tmp_path: Path) -> None:
    output = tmp_path / "output"
    module = generator()
    module.generate(source, output=output)
    skill = output / "plugin/skills/cacheopt-audit/SKILL.md"
    skill.write_text(skill.read_text() + "\nInjected drift\n", encoding="utf-8")
    before = skill.read_bytes()
    assert module.generate(source, output=output, check=True)["ok"] is False
    assert skill.read_bytes() == before


@pytest.mark.parametrize("mutation", ["source", "claim", "technique", "url", "locator"])
def test_bad_registry_never_writes_an_incomplete_payload(
    source: Path, tmp_path: Path, mutation: str,
) -> None:
    path = source / "knowledge/claims.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    if mutation == "source":
        data["claims"][0]["sources"] = []
    elif mutation == "claim":
        data["claims"].pop(0)
    elif mutation == "technique":
        data["techniques"].pop(0)
    elif mutation == "url":
        data["claims"][0]["sources"][0]["url"] = "https://user:secret@example.com/private"
    else:
        data["claims"][0]["sources"][0]["locator"] = ""
    path.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "output"
    with pytest.raises(ValueError):
        generator().generate(source, output=output)
    assert not output.exists()


@pytest.mark.parametrize("mutation", ["verification", "link", "claim", "case", "both"])
def test_parity_rejects_missing_links_claims_and_verification(
    source: Path, tmp_path: Path, mutation: str,
) -> None:
    module = generator()
    output = tmp_path / "output"
    module.generate(source, output=output)
    skill = output / "plugin/skills/cacheopt-audit/SKILL.md"
    text = skill.read_text(encoding="utf-8")
    if mutation == "verification":
        text = text.replace("## First substantive step: verify current sources", "## Do the audit")
    elif mutation == "link":
        text += "\n[escape](../../../../outside.md)\n"
    elif mutation == "claim":
        text = text.replace("OPENAI_PREFIX", "UNKNOWN_CLAIM")
    elif mutation == "case":
        path = output / "plugin/verification-cases.json"
        cases = json.loads(path.read_text())
        cases["cases"].pop()
        path.write_text(json.dumps(cases), encoding="utf-8")
    else:
        for path in [output / "plugin/references/techniques.md", output / "docs/techniques.md"]:
            path.write_text(path.read_text().replace("T_COMPACTION", ""), encoding="utf-8")
    skill.write_text(text, encoding="utf-8")
    assert module.validate_generated(source, output=output)


def test_rejects_unreviewed_plugin_files(source: Path, tmp_path: Path) -> None:
    module = generator()
    output = tmp_path / "output"
    module.generate(source, output=output)
    extra = output / "plugin/maintainer/refresh.md"
    extra.parent.mkdir()
    extra.write_text("owner procedure", encoding="utf-8")
    assert any("unexpected" in error for error in module.validate_generated(source, output=output))


def test_link_validation_prevents_scheme_and_path_escapes() -> None:
    errors = generator().validate_links({
        "plugin/skills/cacheopt-audit/SKILL.md": (
            b"[script](javascript:alert) [escape](../../../../outside.md) "
            b"[missing](missing.md) [anchor](#absent)"
        ),
    })
    assert len(errors) == 4


def test_generated_site_escapes_registry_content_and_needs_no_remote_assets(
    source: Path, tmp_path: Path,
) -> None:
    path = source / "knowledge/claims.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["claims"][0]["assertion"] = '<script>alert("canary")</script>'
    path.write_text(json.dumps(data), encoding="utf-8")
    output = tmp_path / "output"
    generator().generate(source, output=output)
    html = (output / "docs/index.html").read_text(encoding="utf-8")
    assert '<script>alert("canary")</script>' not in html
    assert "&lt;script&gt;" in html
    assert '<meta name="viewport"' in html
    assert '<script src="http' not in html and '<link href="http' not in html


def test_module_cli_returns_nonzero_for_missing_generated_content(source: Path) -> None:
    module = generator()
    assert module.main(["--root", str(source), "--check"]) == 1
    assert module.main(["--root", str(source)]) == 0
    assert module.main(["--root", str(source), "--check"]) == 0


def test_reproducible_generation_is_byte_identical(source: Path, tmp_path: Path) -> None:
    module = generator()
    first, second = tmp_path / "first", tmp_path / "second"
    module.generate(source, output=first)
    module.generate(source, output=second)
    first_files = {p.relative_to(first).as_posix(): p.read_bytes() for p in first.rglob("*") if p.is_file()}
    second_files = {p.relative_to(second).as_posix(): p.read_bytes() for p in second.rglob("*") if p.is_file()}
    assert first_files == second_files


@pytest.mark.parametrize("mutation", ["verification", "changed", "sources", "case"])
def test_shared_generator_omissions_cannot_pass_parity(
    source: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mutation: str,
) -> None:
    module = generator()
    if mutation == "verification":
        monkeypatch.setattr(module, "VERIFICATION", "")
    elif mutation == "changed":
        monkeypatch.setattr(module, "VERIFICATION", module.VERIFICATION.replace("**Changed:**", ""))
    elif mutation == "sources":
        monkeypatch.setattr(module, "_checklist", lambda *_: "[unrelated](https://example.com/)\n")
    else:
        monkeypatch.delitem(module.CASE_CHECKS, "prefix-quality")
    output = tmp_path / "output"
    with pytest.raises(ValueError):
        module.generate(source, output=output)
    assert not output.exists()


def test_research_banner_reads_authoritative_semantic_refresh_state(source: Path, tmp_path: Path) -> None:
    state = source / "maintainer/state.json"
    state.parent.mkdir()
    state.write_text(json.dumps({"last_successful_refresh": "2026-11-28T10:00:00Z"}))
    output = tmp_path / "output"
    generator().generate(source, output=output)
    assert "2026-11-28T10:00:00Z" in (output / "docs/index.html").read_text(encoding="utf-8")


def test_site_heading_ids_are_unique_for_keyboard_navigation(source: Path) -> None:
    class Ids(HTMLParser):
        def __init__(self) -> None:
            super().__init__()
            self.values: list[str] = []

        def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
            self.values.extend(value for key, value in attrs if key == "id" and value is not None)

    parser = Ids()
    parser.feed(generator().generated_files(source)["docs/index.html"].decode())
    assert len(parser.values) == len(set(parser.values))


def test_generator_refuses_a_linked_output_root(source: Path, tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    linked = tmp_path / "linked"
    try:
        linked.symlink_to(outside, target_is_directory=True)
    except OSError:
        pytest.skip("Windows symlink permission unavailable")
    with pytest.raises(ValueError):
        generator().generate(source, output=linked)
    assert list(outside.iterdir()) == []


def test_every_adapter_keeps_the_full_procedure_contract(source: Path) -> None:
    files = generator().generated_files(source)
    definitions = json.loads(files["plugin/conformance.json"])["definitions"]
    required = {"id", "role", "trigger", "inputs", "steps", "outputs", "claim_ids", "technique_ids",
                "safety_checks", "worked_examples", "failure_fixes", "verification_cases", "docs"}
    for definition in definitions:
        assert required <= definition.keys()
        assert definition["steps"][0] == "verify-current-sources"


def test_site_registry_date_follows_the_registry(source: Path) -> None:
    path = source / "knowledge/claims.json"
    data = json.loads(path.read_text(encoding="utf-8"))
    data["as_of"] = "2026-12-01"
    path.write_text(json.dumps(data), encoding="utf-8")
    html = generator().generated_files(source)["docs/index.html"].decode()
    assert "Stored knowledge as-of 2026-12-01" in html


def test_copyable_unverified_example_is_accepted_as_unverified(source: Path) -> None:
    from cacheopt.evidence import validate_verification, verification_template

    files = generator().generated_files(source)
    text = files["plugin/references/verification.md"].decode()
    match = re.search(r"```json\n(.*?)\n```", text, re.DOTALL)
    assert match is not None
    record = json.loads(match.group(1))
    envelope = verification_template(["OPENAI_PREFIX"])
    envelope["records"] = [record]
    checked = validate_verification(envelope, ["OPENAI_PREFIX"])
    assert checked["records"][0]["errors"] == []
    assert checked["records"][0]["outcome"] == "unverified"
    assert checked["records"][0]["source_status"] == "tool-unavailable"


def test_checkout_marketplace_resolves_to_the_standalone_subtree(source: Path) -> None:
    files = generator().generated_files(source)
    assert ".claude-plugin/marketplace.json" in files
    marketplace = json.loads(files[".claude-plugin/marketplace.json"])
    assert marketplace["owner"]["name"] == "litellm-cache-optimizer contributors"
    assert marketplace["plugins"][0]["source"] == "./plugin"
    assert marketplace["plugins"][0]["name"] == "litellm-cache-optimizer"
    assert "version" not in marketplace["plugins"][0]


def test_research_line_endings_do_not_change_generated_bytes(source: Path, tmp_path: Path) -> None:
    lf_root, crlf_root = tmp_path / "lf", tmp_path / "crlf"
    for destination in (lf_root, crlf_root):
        shutil.copytree(source, destination)
    for note in (source / "knowledge/notes").glob("*.md"):
        text = note.read_text(encoding="utf-8")
        (lf_root / "knowledge/notes" / note.name).write_bytes(text.encode("utf-8"))
        (crlf_root / "knowledge/notes" / note.name).write_bytes(
            text.replace("\n", "\r\n").encode("utf-8")
        )
    lf_files = generator().generated_files(lf_root)
    crlf_files = generator().generated_files(crlf_root)
    drift = [path for path, payload in lf_files.items() if crlf_files.get(path) != payload]
    assert not drift, f"{len(drift)} files depend on checkout line endings: {drift[:5]}"


def test_research_hashes_match_canonical_exported_bytes(source: Path) -> None:
    note = source / "knowledge/notes/F01-semantics.md"
    note.write_bytes(b"# Complete example\r\n\r\nKeep all research content.\r\n")
    files = generator().generated_files(source)
    exported = files["docs/research/F01-semantics.md"]
    assert exported == b"# Complete example\n\nKeep all research content.\n"
    match = re.search(
        r"\(research/F01-semantics\.md\).*SHA-256 ([0-9a-f]{64})",
        files["docs/research.md"].decode("utf-8"),
    )
    assert match is not None
    assert match.group(1) == hashlib.sha256(exported).hexdigest()
