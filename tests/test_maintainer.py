"""Owner refresh gates and source probes never fabricate semantic verification."""

from __future__ import annotations

import hashlib
import importlib
import json
import tarfile
import zipfile
from pathlib import Path
from typing import Any

import pytest

NOW = "2026-11-29T12:00:00+00:00"
START = "2026-11-29T10:00:00+00:00"


def module(name: str) -> Any:
    return importlib.import_module("maintainer." + name)


def repo(tmp_path: Path) -> Path:
    (tmp_path / "knowledge").mkdir()
    (tmp_path / "maintainer").mkdir()
    claim = {
        "id": "A",
        "provider": "openai",
        "scope": "fixture model/API",
        "assertion": "Stored rule",
        "as_of": "2026-11-01",
        "sources": [{"url": "https://docs.example.com/rule", "locator": "Rule"}],
    }
    (tmp_path / "knowledge/claims.json").write_text(
        json.dumps(
            {
                "schema_version": 1,
                "last_successful_refresh": None,
                "claims": [claim],
                "techniques": [{"id": "T", "claim_ids": ["A"]}],
            }
        )
    )
    (tmp_path / "maintainer/state.json").write_text(
        json.dumps({"schema_version": 1, "last_successful_refresh": None})
    )
    return tmp_path


def source() -> dict[str, Any]:
    return {
        "id": "source-1",
        "url": "https://docs.example.com/rule",
        "claim_ids": ["A"],
        "baseline": {"sha256": hashlib.sha256(b"old").hexdigest(), "etag": 'W/"old"'},
    }


@pytest.mark.parametrize(
    ("status", "body", "baseline", "expected"),
    [
        (200, b"old", True, "unchanged"),
        (200, b"new", True, "changed"),
        (200, b"old", False, "baseline_missing"),
        (304, b"", True, "validator_unchanged"),
        (304, b"", False, "baseline_missing"),
        (404, b"", True, "missing"),
        (410, b"", True, "missing"),
        (429, b"", True, "rate_limited"),
        (302, b"", True, "redirect_rejected"),
        (500, b"", True, "unreachable"),
    ],
)
def test_probe_classifies_transport_without_semantic_assessment(
    status: int,
    body: bytes,
    baseline: bool,
    expected: str,
) -> None:
    s = source()
    if not baseline:
        s["baseline"] = None
    result = module("staleness").probe(
        s,
        {"docs.example.com"},
        now=NOW,
        transport=lambda *_: (status, {"content-type": "text/plain"}, body),
    )
    assert result["source_status"] == expected
    assert result["outcome"] == "unverified"
    assert result["source_freshness"] == "unknown"
    assert "body" not in result


@pytest.mark.parametrize(
    "url",
    [
        "http://docs.example.com/rule",
        "https://user:secret@docs.example.com/rule",
        "https://docs.example.com:444/rule",
        "https://evil.example/rule",
        "https://127.0.0.1/rule",
        "https://docs.example.com/rule?token=secret",
    ],
)
def test_unsafe_source_never_reaches_transport(url: str) -> None:
    s = source()
    s["url"] = url

    def forbidden(*_: Any) -> Any:
        pytest.fail("An unsafe destination reached the transport")

    result = module("staleness").probe(s, {"docs.example.com"}, now=NOW, transport=forbidden)
    assert result["source_status"] == "rejected"
    assert "secret" not in json.dumps(result)


@pytest.mark.parametrize("body", [b"x" * 33, b"<html>Verify you are human</html>"])
def test_oversized_or_antibot_response_is_unverified(body: bytes) -> None:
    result = module("staleness").probe(
        source(),
        {"docs.example.com"},
        now=NOW,
        max_bytes=32,
        transport=lambda *_: (200, {"content-type": "text/html"}, body),
    )
    assert result["source_status"] in {"oversized", "blocked"}
    assert result["outcome"] == "unverified"


def test_fetch_errors_cannot_leak_credentials() -> None:
    def failed(*_: Any) -> Any:
        raise OSError("token=CANARY_SECRET https://user:pass@host")

    result = module("staleness").probe(source(), {"docs.example.com"}, now=NOW, transport=failed)
    assert result["source_status"] == "unreachable"
    assert "CANARY" not in json.dumps(result)


def test_dns_private_address_rejected_before_connect(monkeypatch: pytest.MonkeyPatch) -> None:
    m = module("staleness")
    monkeypatch.setattr(
        m.socket, "getaddrinfo", lambda *a, **kw: [(2, 1, 6, "", ("127.0.0.1", 443))]
    )
    with pytest.raises(ValueError, match="public"):
        m.resolve_public("docs.example.com", 0.5)


def test_staleness_does_not_accept_baseline_or_advance_refresh(tmp_path: Path) -> None:
    root = repo(tmp_path)
    manifest = {"allowed_hosts": ["docs.example.com"], "sources": [source()]}
    path = root / "maintainer/sources.json"
    path.write_text(json.dumps(manifest))
    before = {
        p: p.read_bytes()
        for p in [path, root / "maintainer/state.json", root / "knowledge/claims.json"]
    }
    result = module("staleness").check(
        root, now=NOW, transport=lambda *_: (200, {"content-type": "text/plain"}, b"new")
    )
    assert result["counts"]["changed"] == 1
    assert result["coverage"] == {"total_claims": 1, "covered_claims": 1, "missing_claim_ids": []}
    assert all(p.read_bytes() == value for p, value in before.items())


def test_prepare_creates_twelve_tasks_but_no_fictional_agents(tmp_path: Path) -> None:
    root = repo(tmp_path)
    run = root / "maintainer/runs/test"
    result = module("refresh").prepare(root, run, now=START)
    assert len(list((run / "tasks").glob("*.json"))) == 12
    assert result["applicable_claim_ids"] == ["A"]
    assert result["agents"] == []
    assert result["status"] == "awaiting_host_orchestrator"
    assert (
        json.loads((root / "maintainer/state.json").read_text())["last_successful_refresh"] is None
    )


def completion(root: Path, run: Path) -> dict[str, Any]:
    m = module("refresh")
    board = json.loads((run / "board.json").read_text())
    for task in board["tasks"]:
        task["status"] = "complete"
    (run / "board.json").write_text(json.dumps(board))

    def artifact(name: str, content: str = "measured fixture output") -> dict[str, str]:
        path = run / name
        path.write_text(content)
        return {
            "path": str(path.relative_to(root)).replace("\\", "/"),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }

    agents = [
        {
            "agent_id": f"actual-host-worker-{i}",
            "pool_id": board["slot_pool_id"],
            "task_id": task["id"],
            "started_at": START,
            "ended_at": "2026-11-29T11:00:00+00:00",
            "report": artifact(f"agent-{i}.md"),
        }
        for i, task in enumerate(board["tasks"])
    ]
    packages = {}
    for kind, name in [
        ("wheel", "fixture.whl"),
        ("sdist", "fixture.tar.gz"),
        ("plugin", "plugin.zip"),
    ]:
        path = run / name
        if kind == "sdist":
            import io

            with tarfile.open(path, "w:gz") as archive:
                info = tarfile.TarInfo("package/src/cacheopt/__init__.py")
                info.size = 1
                archive.addfile(info, io.BytesIO(b"x"))
        else:
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr("cacheopt/__init__.py", b"x")
        packages[kind] = {
            "path": str(path.relative_to(root)).replace("\\", "/"),
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
        }
    return {
        "schema_version": 1,
        "run_id": board["run_id"],
        "completed_at": NOW,
        "applicable_claim_ids": ["A"],
        "agents": agents,
        "package_artifacts": packages,
        "claim_assessments": [
            {
                "claim_id": "A",
                "outcome": "confirmed",
                "assessed_by": "actual-host-worker-0",
                "independently_reviewed_by": "actual-host-worker-11",
                "assertion": "Stored rule",
                "scope": "fixture model/API",
                "checked_at": NOW,
                "sources": [
                    {
                        "url": "https://docs.example.com/rule",
                        "locator": "Rule",
                        "evidence": "The rule applies to the scoped model/API.",
                        "source_status": "fetched",
                        "retrieved_at": START,
                        "retrieval_method": "page_fetch",
                        "source_freshness": "unknown",
                        "content_digest": "a" * 64,
                    }
                ],
            }
        ],
        "checks": {
            name: {
                "status": "passed",
                "command": "fixture validation",
                "coverage": {"applicable": 1, "passed": 1, "failed": 0, "skipped": 0},
                "exit_code": 0,
                "evidence": artifact(name + ".txt"),
            }
            for name in m.REQUIRED_CHECKS
        },
        "reports": {
            "markdown": artifact(
                "report.md",
                "# Refresh\n"
                + "\n".join(
                    "## " + name.replace("_", " ") + "\nFixture report."
                    for name in m.REPORT_SECTIONS
                ),
            ),
            "json": artifact(
                "report.json",
                json.dumps(
                    {
                        "run_id": board["run_id"],
                        "applicable_claim_ids": ["A"],
                        "coverage": {
                            "applicable": 1,
                            "confirmed": 1,
                            "changed": 0,
                            "unverified": 0,
                        },
                        **{name: [] for name in m.REPORT_SECTIONS},
                    }
                ),
            ),
        },
    }


@pytest.mark.parametrize(
    "defect",
    [
        "missing_claim",
        "duplicate_claim",
        "unknown_claim",
        "unverified",
        "future",
        "date_gap",
        "no_evidence",
        "search_only",
        "missing_check",
        "failed_check",
        "only_manifests",
        "different_pool",
        "not_concurrent",
        "missing_report",
        "tampered_report",
        "incomplete_board",
        "omitted_dependency",
        "no_packages",
        "unreachable",
        "no_independent_review",
        "check_gap",
        "task_claim_gap",
        "claim_future_date",
    ],
)
def test_finish_refuses_incomplete_refresh_without_state_change(
    tmp_path: Path, defect: str
) -> None:
    root = repo(tmp_path)
    run = root / "maintainer/runs/test"
    m = module("refresh")
    m.prepare(root, run, now=START)
    result = completion(root, run)
    a = result["claim_assessments"][0]
    if defect == "missing_claim":
        result["claim_assessments"] = []
    elif defect == "duplicate_claim":
        result["claim_assessments"].append(a)
    elif defect == "unknown_claim":
        a["claim_id"] = "UNKNOWN"
    elif defect == "unverified":
        a["outcome"] = "unverified"
    elif defect == "future":
        a["checked_at"] = "2026-12-01T00:00:00+00:00"
    elif defect == "date_gap":
        a["sources"][0]["retrieved_at"] = "2026-11-01T00:00:00+00:00"
    elif defect == "no_evidence":
        a["sources"][0]["evidence"] = ""
    elif defect == "search_only":
        a["sources"][0]["retrieval_method"] = "search_snapshot"
    elif defect == "missing_check":
        result["checks"].pop(m.REQUIRED_CHECKS[0])
    elif defect == "failed_check":
        result["checks"][m.REQUIRED_CHECKS[0]]["exit_code"] = 1
    elif defect == "check_gap":
        result["checks"][m.REQUIRED_CHECKS[0]]["coverage"]["skipped"] = 1
    elif defect == "unreachable":
        a["sources"][0]["source_status"] = "unreachable"
    elif defect == "no_independent_review":
        a.pop("independently_reviewed_by")
    elif defect == "no_packages":
        result.pop("package_artifacts")
    elif defect == "only_manifests":
        result["agents"] = []
    elif defect == "different_pool":
        result["agents"][0]["pool_id"] = "different"
    elif defect == "not_concurrent":
        result["agents"][0]["ended_at"] = START
    elif defect == "missing_report":
        result["reports"].pop("markdown")
    elif defect == "tampered_report":
        (run / "report.md").write_text("tampered")
    elif defect == "incomplete_board":
        b = json.loads((run / "board.json").read_text())
        b["tasks"][0]["status"] = "queued"
        (run / "board.json").write_text(json.dumps(b))
    elif defect == "omitted_dependency":
        k = json.loads((root / "knowledge/claims.json").read_text())
        k["techniques"][0]["claim_ids"].append("MISSING")
        (root / "knowledge/claims.json").write_text(json.dumps(k))
    elif defect == "task_claim_gap":
        b = json.loads((run / "board.json").read_text())
        for task in b["tasks"]:
            task["claim_ids"] = []
        (run / "board.json").write_text(json.dumps(b))
    elif defect == "claim_future_date":
        k = json.loads((root / "knowledge/claims.json").read_text())
        k["claims"][0]["as_of"] = "2027-01-01"
        (root / "knowledge/claims.json").write_text(json.dumps(k))
    (run / "result.json").write_text(json.dumps(result))
    before = (root / "maintainer/state.json").read_bytes()
    with pytest.raises(ValueError):
        m.finish(root, run, now=NOW)
    assert (root / "maintainer/state.json").read_bytes() == before


def test_complete_refresh_advances_only_owner_state(tmp_path: Path) -> None:
    root = repo(tmp_path)
    run = root / "maintainer/runs/test"
    m = module("refresh")
    m.prepare(root, run, now=START)
    result = completion(root, run)
    (run / "result.json").write_text(json.dumps(result))
    original = (root / "knowledge/claims.json").read_bytes()
    state = m.finish(root, run, now=NOW)
    assert state["last_successful_refresh"] == NOW
    assert state["coverage"] == {"applicable": 1, "confirmed": 1, "changed": 0, "unverified": 0}
    assert (root / "knowledge/claims.json").read_bytes() == original


@pytest.mark.parametrize("name", ["package.whl", "plugin.zip", "source.tar.gz"])
def test_actual_archive_inspection_rejects_owner_tooling(tmp_path: Path, name: str) -> None:
    path = tmp_path / name

    def build(member: str) -> None:
        if name.endswith(".tar.gz"):
            import io

            with tarfile.open(path, "w:gz") as archive:
                info = tarfile.TarInfo(member)
                info.size = 1
                archive.addfile(info, io.BytesIO(b"x"))
        else:
            with zipfile.ZipFile(path, "w") as archive:
                archive.writestr(member, b"x")

    build("package/skills/cacheopt/SKILL.md")
    module("refresh").validate_package_artifact(path)
    build("package/maintainer/refresh/SKILL.md")
    with pytest.raises(ValueError, match="maintainer"):
        module("refresh").validate_package_artifact(path)


@pytest.mark.parametrize("existing", [False, True])
def test_issue_publisher_creates_once_then_updates_marked_bot_issue(existing: bool) -> None:
    seen: list[str] = []
    report = {
        "schema_version": 1,
        "checked_at": NOW,
        "counts": {"changed": 1, "unreachable": 2},
        "sources": [],
    }

    def api(method: str, path: str, payload: Any) -> tuple[int, Any]:
        seen.append(method)
        if method == "GET":
            return 200, (
                [
                    {
                        "number": 7,
                        "body": "<!-- cacheopt-staleness:2026-11 -->",
                        "user": {"type": "Bot", "login": "github-actions[bot]"},
                    }
                ]
                if existing
                else []
            )
        assert payload["body"].startswith("<!-- cacheopt-staleness:2026-11 -->")
        return (200 if existing else 201), {
            "number": 7,
            "html_url": "https://github.com/owner/repo/issues/7",
        }

    result = module("issues").publish(report, "owner/repo", "123", api=api)
    assert result["action"] == ("updated" if existing else "created")
    assert seen == ["GET", "PATCH" if existing else "POST"]


def test_issue_api_failure_is_not_reported_as_creation() -> None:
    def api(method: str, *_: Any) -> tuple[int, Any]:
        return (200, []) if method == "GET" else (403, {"message": "secret"})

    with pytest.raises(ValueError, match="publication"):
        module("issues").publish(
            {"checked_at": NOW, "counts": {}, "sources": []}, "owner/repo", "123", api=api
        )


def test_pinned_transport_reads_connection_close_without_re_resolving_hostname(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    m = module("staleness")
    destinations = []
    hostnames = []

    class Socket:
        def settimeout(self, value: float) -> None:
            assert 0 < value <= 1

        def connect(self, address: tuple[str, int]) -> None:
            destinations.append(address)

        def close(self) -> None:
            pass

    class Context:
        def wrap_socket(self, raw: Socket, *, server_hostname: str) -> Socket:
            hostnames.append(server_hostname)
            return raw

    class Response:
        status = 200

        def getheaders(self) -> list[tuple[str, str]]:
            return [("Content-Type", "text/plain")]

        def read1(self, _: int) -> bytes:
            return chunks.pop(0)

    class Connection:
        sock: Socket | None = None

        def __init__(self, host: str, *, timeout: float) -> None:
            assert host == "docs.example.com"

        def request(self, method: str, path: str, *, headers: dict[str, str]) -> None:
            assert method == "GET" and path == "/rule"
            assert "Authorization" not in headers

        def getresponse(self) -> Response:
            self.sock = None  # Standard HTTPConnection detaches a connection-close response.
            return Response()

        def close(self) -> None:
            pass

    chunks = [b"safe", b""]
    monkeypatch.setattr(m, "resolve_public", lambda *_: (2, "93.184.216.34"))
    monkeypatch.setattr(m.socket, "socket", lambda *_: Socket())
    monkeypatch.setattr(m.ssl, "create_default_context", Context)
    monkeypatch.setattr(m.http.client, "HTTPSConnection", Connection)
    assert m.https_get("https://docs.example.com/rule", {}, 1, 32) == (
        200,
        {"content-type": "text/plain"},
        b"safe",
    )
    assert destinations == [("93.184.216.34", 443)]
    assert hostnames == ["docs.example.com"]


def test_issue_body_uses_bounded_claim_identifiers_never_fetched_page_text() -> None:
    published = []

    def api(method: str, path: str, payload: Any) -> tuple[int, Any]:
        if method == "GET":
            return 200, []
        published.append(payload["body"])
        return 201, {"number": 1, "html_url": "https://github.com/owner/repo/issues/1"}

    module("issues").publish(
        {
            "checked_at": NOW,
            "counts": {"changed": 1},
            "sources": [
                {
                    "source_status": "changed",
                    "claim_ids": ["OPENAI_PREFIX", "$(SECRET)"],
                    "body": "<script>CANARY_SECRET</script>",
                }
            ],
        },
        "owner/repo",
        "123",
        api=api,
    )
    assert "OPENAI_PREFIX" in published[0]
    assert "CANARY_SECRET" not in published[0]
    assert "$(SECRET)" not in published[0]


def test_real_distribution_builds_and_generated_plugin_exclude_owner_assets(tmp_path: Path) -> None:
    root = Path(__file__).resolve().parents[1]
    backend = importlib.import_module("_build_backend")
    generated = module("generate").generated_files(root)
    plugin = tmp_path / "plugin.zip"
    with zipfile.ZipFile(plugin, "w") as archive:
        for name, payload in generated.items():
            if name.startswith("plugin/"):
                archive.writestr(name.removeprefix("plugin/"), payload)
    wheel = tmp_path / backend.build_wheel(str(tmp_path))
    sdist = tmp_path / backend.build_sdist(str(tmp_path))
    for path in [wheel, sdist, plugin]:
        module("refresh").validate_package_artifact(path)
    with zipfile.ZipFile(plugin) as archive:
        assert "plugin.json" in archive.namelist()
        assert any(name.startswith("skills/") for name in archive.namelist())


def test_deadline_interrupts_a_response_that_keeps_the_socket_open(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    import threading

    m = module("staleness")
    closed = threading.Event()

    class Socket:
        def settimeout(self, _: float) -> None:
            pass

        def connect(self, _: object) -> None:
            pass

        def shutdown(self, _: object) -> None:
            closed.set()

        def close(self) -> None:
            pass

    class Context:
        def wrap_socket(self, raw: Socket, **_: object) -> Socket:
            return raw

    class Response:
        status = 200

        def getheaders(self) -> list[tuple[str, str]]:
            return []

        def read1(self, _: int) -> bytes:
            assert closed.wait(0.25), "Absolute deadline did not interrupt a held-open response"
            raise TimeoutError

    class Connection:
        def __init__(self, *_: object, **kw: object) -> None:
            pass

        def request(self, *_: object, **kw: object) -> None:
            pass

        def getresponse(self) -> Response:
            return Response()

        def close(self) -> None:
            pass

    monkeypatch.setattr(m, "resolve_public", lambda *_: (2, "93.184.216.34"))
    monkeypatch.setattr(m.socket, "socket", lambda *_: Socket())
    monkeypatch.setattr(m.ssl, "create_default_context", Context)
    monkeypatch.setattr(m.http.client, "HTTPSConnection", Connection)
    with pytest.raises(TimeoutError):
        m.https_get("https://docs.example.com/rule", {}, 0.01, 32)


def test_archive_windows_drive_path_is_rejected(tmp_path: Path) -> None:
    path = tmp_path / "unsafe.zip"
    with zipfile.ZipFile(path, "w") as archive:
        archive.writestr("C:/owner/refresh.py", "unsafe")
    with pytest.raises(ValueError, match="unsafe"):
        module("refresh").validate_package_artifact(path)


def test_monthly_issue_identity_uses_utc_month_across_timezone_boundary() -> None:
    bodies = []

    def api(method: str, _: str, payload: Any) -> tuple[int, Any]:
        if method == "GET":
            return 200, []
        bodies.append(payload["body"])
        return 201, {"number": 1, "html_url": "https://github.com/owner/repo/issues/1"}

    module("issues").publish(
        {"checked_at": "2026-12-01T00:30:00+05:30", "counts": {}, "sources": []},
        "owner/repo",
        "123",
        api=api,
    )
    assert bodies[0].startswith("<!-- cacheopt-staleness:2026-11 -->")


def test_probe_of_an_unrelated_page_does_not_cover_a_claims_primary_source(tmp_path: Path) -> None:
    root = repo(tmp_path)
    wrong = source()
    wrong["url"] = "https://docs.example.com/unrelated"
    (root / "maintainer/sources.json").write_text(
        json.dumps({"allowed_hosts": ["docs.example.com"], "sources": [wrong]})
    )
    report = module("staleness").check(
        root, now=NOW, transport=lambda *_: (200, {"content-type": "text/plain"}, b"old")
    )
    assert report["coverage"]["missing_claim_ids"] == ["A"]
    assert report["coverage"]["covered_claims"] == 0


@pytest.mark.parametrize("kind", ["human", "pull_request"])
def test_issue_deduplication_does_not_take_over_human_issues_or_pull_requests(kind: str) -> None:
    methods = []

    def api(method: str, _: str, payload: Any) -> tuple[int, Any]:
        methods.append(method)
        if method == "GET":
            item = {
                "number": 2,
                "body": "<!-- cacheopt-staleness:2026-11 -->",
                "user": {"type": "Bot", "login": "github-actions[bot]"},
            }
            if kind == "human":
                item["user"] = {"type": "User", "login": "a-human"}
            else:
                item["pull_request"] = {}
            return 200, [item]
        return 201, {"number": 3, "html_url": "https://github.com/owner/repo/issues/3"}

    module("issues").publish(
        {"checked_at": NOW, "counts": {}, "sources": []}, "owner/repo", "123", api=api
    )
    assert methods == ["GET", "POST"]
