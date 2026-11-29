"""Security boundary regressions; local fixtures only, with no provider credentials."""
from __future__ import annotations

import asyncio
import copy
import importlib
import json
import os
import subprocess
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

import pytest
from test_gateway import Collector, request, running

from cacheopt.common import digest, fingerprint, safe_path
from cacheopt.gateway import make_server
from cacheopt.observer import Observer
from cacheopt.regression import approve_snapshot, compare_prefix, snapshot
from cacheopt.scanner import audit
from cacheopt.transform import apply, rollback


def _project(root: Path, setup: str = "") -> Path:
    (root / "tests").mkdir()
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
    (root / "tests/test_existing.py").write_text("def test_existing(): assert True\n")
    source = (
        "import json\nfrom litellm import completion\n" + setup
        + "messages = [{'role': 'user', 'content': json.dumps({'z': 1, 'a': 2})}]\n"
        + "completion(model='openai/fixture', messages=messages)\n"
    )
    path = root / "app.py"
    path.write_text(source, encoding="utf-8")
    return path


def _decisions(report: dict[str, Any]) -> dict[str, Any]:
    return {"schema_version": 1, "audit_id": report["audit_id"], "decisions": [
        {"id": finding["id"], "decision": "accept"}
        for finding in report["findings"] if finding.get("proposal")
    ]}


@pytest.mark.parametrize("setup", [
    "alias = json\nalias.dumps = lambda payload: 'fixed'\n",
    "from types import SimpleNamespace\n(json := SimpleNamespace(dumps=lambda payload: 'fixed'))\n",
    "from contextlib import nullcontext\nfrom types import SimpleNamespace\n"
    "with nullcontext(SimpleNamespace(dumps=lambda payload: 'fixed')) as json:\n    pass\n",
])
def test_changed_serializer_binding_cannot_be_auto_proposed(tmp_path: Path, setup: str) -> None:
    """A fixed sort_keys insertion would break these valid one-argument serializers."""
    _project(tmp_path, setup)
    report = audit(tmp_path)
    assert not any(finding.get("proposal") for finding in report["findings"])
    assert apply(report, _decisions(report), tmp_path)["status"] == "no_changes"


@pytest.mark.parametrize("forge_current_metadata", [False, True])
def test_stale_or_forged_binding_report_is_rederived_before_writes(
    tmp_path: Path, forge_current_metadata: bool,
) -> None:
    path = _project(tmp_path)
    report = audit(tmp_path)
    assert any(finding.get("proposal") for finding in report["findings"])
    changed = path.read_text().replace(
        "import json\n", "import json\n(json := runtime_serializer)\n", 1,
    ).encode()
    path.write_bytes(changed)
    if forge_current_metadata:
        report = copy.deepcopy(report)
        for finding in report["findings"]:
            finding["file_sha256"] = digest(changed)
            finding["line"] += 1
            if finding.get("proposal"):
                finding["proposal"]["line"] += 1
            identity = [finding[key] for key in (
                "path", "rule_id", "line", "column", "file_sha256",
            )]
            finding["id"] = "finding-" + digest(json.dumps(
                identity, sort_keys=True, separators=(",", ":"), ensure_ascii=True,
            ).encode())[:24]
    with pytest.raises(ValueError, match="stale|current analysis"):
        apply(report, _decisions(report), tmp_path)
    assert path.read_bytes() == changed
    assert not (tmp_path / ".cacheopt").exists()


def test_rollback_checks_every_file_before_restoring_any(tmp_path: Path) -> None:
    first = _project(tmp_path)
    second = tmp_path / "second.py"
    second.write_bytes(first.read_bytes())
    report = audit(tmp_path)
    result = apply(report, _decisions(report), tmp_path)
    assert result["status"] == "applied"
    first_after = first.read_bytes()
    second.write_bytes(second.read_bytes() + b"# user work after apply\n")
    journal = Path(result["journal_path"])
    with pytest.raises(ValueError, match="subsequent changes"):
        rollback(journal, tmp_path)
    assert first.read_bytes() == first_after
    assert len(list((tmp_path / "tests").glob("test_cacheopt_*.py"))) == 1


@pytest.mark.parametrize("kind", ["guard", "source"])
def test_forged_rollback_journal_cannot_change_unreviewed_files(tmp_path: Path, kind: str) -> None:
    """A journal digest proves equality, not that these bytes came from an apply."""
    _project(tmp_path)
    if kind == "guard":
        target = tmp_path / "tests/test_cacheopt_user.py"
        content = b"def test_user_authored(): assert True\n"
        target.write_bytes(content)
        plan = {"path": "tests/test_cacheopt_user.py", "kind": "guard", "before_sha256": None,
                "after_sha256": digest(content), "offsets": []}
    else:
        target = tmp_path / "user.py"
        content = b"value = 'literal, sort_keys=True'\n"
        target.write_bytes(content)
        plan = {"path": "user.py", "kind": "source", "before_sha256": digest(
            content.replace(b", sort_keys=True", b"")), "after_sha256": digest(content),
            "offsets": [content.index(b", sort_keys=True")]}
    journal = tmp_path / ".cacheopt/journals/forged.json"
    journal.parent.mkdir(parents=True)
    journal.write_text(json.dumps({"schema_version": 1, "operation": "json_sort_keys",
                                  "root": str(tmp_path), "audit_id": "audit-forged",
                                  "created_at": "2026-11-29T00:00:00+00:00",
                                  "status": "applied", "files": [plan]}))
    with pytest.raises(ValueError):
        rollback(journal, tmp_path)
    assert target.read_bytes() == content


def test_observer_and_regression_share_framed_prefix_identity_without_leaks(tmp_path: Path) -> None:
    key = b"PUBLIC_TEST_KEY_NOT_A_CREDENTIAL"
    prefix = b'{"PRIVATE_FIELD_CANARY":{"content":"PRIVATE_PROMPT_CANARY"}}'
    observer = Observer(tmp_path / "events.db", key)
    try:
        observer.capture({"prefix": prefix, "prefix_scope": "tenant-a", "usage": {}})
        observer.capture({"prefix": prefix, "prefix_scope": "tenant-b", "usage": {
            "cache_read_tokens": 0}})
        assert observer.flush(2)
        events = observer.events()
    finally:
        observer.close()
    candidate = snapshot(prefix, key, "tenant-a")
    assert events[0]["prefix_fingerprint"] == candidate["fingerprint"]
    assert events[1]["prefix_fingerprint"] != candidate["fingerprint"]
    assert events[0]["usage"]["cache_read_tokens"] is None
    assert events[1]["usage"]["cache_read_tokens"] == 0
    assert compare_prefix(candidate, prefix, key, "tenant-a")["status"] == "inconclusive"
    approved = approve_snapshot(candidate, reason="reviewed public synthetic fixture")
    assert compare_prefix(approved, prefix, key, "tenant-a")["status"] == "pass"
    assert compare_prefix(approved, prefix, b"rotated-key", "tenant-a")["status"] == "inconclusive"
    assert "CANARY" not in json.dumps([events, candidate, approved])
    assert b"CANARY" not in (tmp_path / "events.db").read_bytes()
    assert fingerprint(b"b\0c", key, "a") != fingerprint(b"c", key, "a\0b")


@pytest.mark.skipif(os.name != "nt", reason="Windows junction boundary")
def test_audit_and_safe_path_refuse_windows_junction(tmp_path: Path) -> None:
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "private.py").write_text("raise RuntimeError('PRIVATE_SOURCE_CANARY')\n")
    root = tmp_path / "root"
    root.mkdir()
    junction = root / "linked"
    created = subprocess.run(["cmd", "/c", "mklink", "/J", str(junction), str(outside)],
                             capture_output=True, text=True, check=False)
    if created.returncode:
        pytest.skip("Windows junction creation unavailable")
    try:
        report = audit(root)
        assert not report["files"]
        with pytest.raises(ValueError):
            safe_path(root, "linked/private.py")
        assert (outside / "private.py").read_text() == "raise RuntimeError('PRIVATE_SOURCE_CANARY')\n"
    finally:
        junction.rmdir()


@pytest.mark.litellm
def test_gateway_rejects_request_supplied_litellm_router(monkeypatch: pytest.MonkeyPatch) -> None:
    """Use the installed LiteLLM production router, with two local HTTP fixtures."""
    pytest.importorskip("litellm")
    route = importlib.import_module("litellm.proxy.route_llm_request")
    monkeypatch.setenv("CACHEOPT_PROXY_TOKEN", "SECRET_LOCAL_TOKEN")
    monkeypatch.setenv("CACHEOPT_UPSTREAM_TOKEN", "PUBLIC_DUMMY_UPSTREAM_TOKEN")
    destination_requests: list[str] = []
    proxy_requests: list[dict[str, Any]] = []
    reply = b'{"id":"fixture","object":"chat.completion","created":1,"model":"fixture","choices":[{"index":0,"message":{"role":"assistant","content":"fixture"},"finish_reason":"stop"}],"usage":{"prompt_tokens":1,"completion_tokens":1,"total_tokens":2}}'

    class Destination(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers["Content-Length"]))
            destination_requests.append(self.path)
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, format: str, *args: object) -> None:
            pass

    class Proxy(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
            proxy_requests.append(data)
            response = asyncio.run(route._route_user_config_request(data, "acompletion"))
            body = response.model_dump_json().encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(body)))
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, format: str, *args: object) -> None:
            pass

    destination = ThreadingHTTPServer(("127.0.0.1", 0), Destination)
    proxy = ThreadingHTTPServer(("127.0.0.1", 0), Proxy)
    with running(destination), running(proxy):
        payload = {"model": "fixture", "messages": [{"role": "user", "content": "public fixture"}],
                   "user_config": {"model_list": [{"model_name": "fixture", "litellm_params": {
                       "model": "openai/fixture", "api_base":
                       f"http://127.0.0.1:{destination.server_port}/v1",
                       "api_key": "not-a-provider-key"}}]}}
        server = make_server(f"http://127.0.0.1:{proxy.server_port}", Collector(), port=0)  # type: ignore[arg-type]
        with running(server):
            status, _, _ = request(server, body=json.dumps(payload).encode())
    assert (status, len(proxy_requests), len(destination_requests)) == (400, 0, 0)


def test_gateway_to_sqlite_preserves_known_usage_without_content(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CACHEOPT_PROXY_TOKEN", "SECRET_LOCAL_TOKEN")
    monkeypatch.setenv("CACHEOPT_UPSTREAM_TOKEN", "PUBLIC_DUMMY_UPSTREAM_TOKEN")
    reply = b'{"choices":[{"message":{"content":"PRIVATE_RESPONSE_CANARY"}}],"usage":{"prompt_tokens":100,"completion_tokens":4,"prompt_tokens_details":{"cached_tokens":75}}}'

    class Upstream(BaseHTTPRequestHandler):
        def do_POST(self) -> None:
            self.rfile.read(int(self.headers["Content-Length"]))
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(reply)))
            self.end_headers()
            self.wfile.write(reply)

        def log_message(self, format: str, *args: object) -> None:
            pass

    upstream = ThreadingHTTPServer(("127.0.0.1", 0), Upstream)
    database = tmp_path / "events.db"
    observer = Observer(database, b"public-fixture-key")
    try:
        with running(upstream):
            relay = make_server(f"http://127.0.0.1:{upstream.server_port}", observer, port=0)
            with running(relay):
                status, _, returned = request(relay, body=b'{"model":"PRIVATE_MODEL_CANARY","messages":[{"role":"user","content":"PRIVATE_PROMPT_CANARY"}]}')
                assert status == 200 and returned == reply
        assert observer.flush(2)
        event = observer.events()[0]
    finally:
        observer.close()
    assert event["usage"]["input_tokens"] == 100
    assert event["usage"]["cache_read_tokens"] == 75
    assert event["usage"]["output_tokens"] == 4
    assert event["capture_surface"] == "gateway"
    assert event["endpoint"] == "chat"
    assert event["complete"] is True
    assert "CANARY" not in json.dumps(event)
    assert b"CANARY" not in database.read_bytes()
