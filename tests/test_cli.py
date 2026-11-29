"""CLI workflows preserve review boundaries and fail closed on missing evidence."""
from __future__ import annotations

import importlib
import importlib.util
import json
import os
import subprocess
import sys
from contextlib import closing
from pathlib import Path
from typing import Any

import pytest


def _cli() -> Any:
    assert importlib.util.find_spec("cacheopt.cli") is not None, "CLI not implemented"
    return importlib.import_module("cacheopt.cli")


def _save(path: Path, data: object) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def _project(root: Path) -> Path:
    root.mkdir()
    (root / "tests").mkdir()
    (root / "pytest.ini").write_text("[pytest]\ntestpaths = tests\n", encoding="utf-8")
    (root / "tests/test_app.py").write_text("def test_ok():\n    assert True\n", encoding="utf-8")
    source = root / "app.py"
    source.write_text(
        "import json\nfrom litellm import completion\n"
        "messages = [{'role': 'system', 'content': json.dumps({'z': 1, 'a': 2})},\n"
        "{'role': 'user', 'content': json.dumps({'y': 3, 'b': 4})}]\n"
        "completion(model='unknown', messages=messages)\n",
        encoding="utf-8",
    )
    return source


def test_audit_stdout_is_read_only_and_module_entrypoint_works(tmp_path: Path) -> None:
    target = tmp_path / "target"
    _project(target)
    before = {path.relative_to(target): path.read_bytes() for path in target.rglob("*")
              if path.is_file()}
    result = subprocess.run([sys.executable, "-m", "cacheopt", "audit", str(target)],
                            capture_output=True, text=True, check=False,
                            env={**os.environ, "PYTHONPATH": str(Path(__file__).parents[1] / "src")})
    assert result.returncode == 0, result.stderr
    assert json.loads(result.stdout)["call_sites"]
    assert before == {path.relative_to(target): path.read_bytes() for path in target.rglob("*")
                      if path.is_file()}


def test_optimize_review_accepted_subset_apply_and_rollback(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    cli = _cli()
    target = tmp_path / "target"
    source = _project(target)
    original = source.read_bytes()
    assert cli.main(["optimize", str(target)]) == 0
    manifest = json.loads(capsys.readouterr().out)
    output = Path(manifest["output_dir"])
    assert not output.is_relative_to(target)
    assert source.read_bytes() == original
    assert not (target / ".cacheopt").exists()
    report = json.loads((output / "audit.json").read_text())
    proposals = [row for row in report["findings"] if row.get("proposal")]
    assert len(proposals) == 2
    decisions = {"schema_version": 1, "audit_id": report["audit_id"], "decisions": [
        {"id": proposals[0]["id"], "decision": "accept"},
        {"id": proposals[1]["id"], "decision": "reject"},
    ]}
    decision_path = _save(output / "accepted.json", decisions)
    assert cli.main(["review", str(output / "audit.json"), "--output", str(output / "again.html")]) == 0
    assert "Export decisions" in (output / "again.html").read_text()
    result_path = output / "results.json"
    assert cli.main(["apply", str(target), "--audit", str(output / "audit.json"),
                     "--decisions", str(decision_path), "--output", str(result_path)]) == 0
    result = json.loads(result_path.read_text())
    assert result["applied"] == [proposals[0]["id"]]
    assert source.read_bytes().count(b"sort_keys=True") == 1
    assert "Unverified" in result_path.with_suffix(".html").read_text()
    assert cli.main(["rollback", str(target), result["journal_path"]]) == 0
    assert source.read_bytes() == original


def test_missing_quality_evidence_is_nonzero_and_never_echoes_content(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    cases = _save(tmp_path / "quality.json", [
        {"baseline_output": "private-output-canary", "optimized_output": "private-output-canary"}
    ])
    code = _cli().main(["regression", "quality", str(cases)])
    captured = capsys.readouterr()
    assert code != 0
    assert json.loads(captured.out)["status"] == "inconclusive"
    assert "private-output-canary" not in captured.out + captured.err


def test_keygen_is_exclusive_and_never_prints_secret(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    cli = _cli()
    key = tmp_path / "workspace.key"
    assert cli.main(["keygen", str(key)]) == 0
    value = key.read_bytes()
    assert len(value) == 32
    assert cli.main(["keygen", str(key)]) != 0
    assert key.read_bytes() == value
    assert value.hex() not in capsys.readouterr().out


def test_snapshot_requires_key_and_approval_and_uses_observation_scope(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    cli = _cli()
    monkeypatch.delenv("CACHEOPT_FINGERPRINT_KEY", raising=False)
    prefix = tmp_path / "prefix.bin"
    prefix.write_bytes(b"private-prefix-canary")
    candidate, baseline, database = [tmp_path / item for item in ("candidate.json", "baseline.json", "events.db")]
    args = ["snapshot", "create", str(prefix), "--output", str(candidate)]
    assert cli.main(args) != 0
    key = tmp_path / "workspace.key"
    key.write_bytes(b"0123456789abcdef0123456789abcdef")
    assert cli.main(args + ["--key-file", str(key), "--scope", "team"]) == 0
    check = ["snapshot", "check", str(candidate), str(prefix), "--key-file", str(key), "--scope", "team"]
    assert cli.main(check) != 0
    assert cli.main(["snapshot", "approve", str(candidate), "--output", str(baseline), "--reason", "reviewed"]) == 0
    assert cli.main(["snapshot", "check", str(baseline), str(prefix), "--key-file", str(key), "--scope", "team"]) == 0
    event = _save(tmp_path / "event.json", {"provider": "mock", "status": "success"})
    assert cli.main(["observe", str(event), "--database", str(database), "--key-file", str(key),
                     "--prefix-file", str(prefix), "--scope", "team"]) == 0
    import sqlite3

    with closing(sqlite3.connect(database)) as connection:
        record = json.loads(connection.execute("SELECT record FROM observations").fetchone()[0])
    assert record["prefix_fingerprint"] == json.loads(baseline.read_text())["fingerprint"]
    assert "private-prefix-canary" not in capsys.readouterr().out


def test_dashboard_opens_existing_sqlite_readonly_and_does_not_create_missing_database(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    cli = _cli()
    missing = tmp_path / "missing.db"
    assert cli.main(["dashboard", str(missing), "--output", str(tmp_path / "missing.html")]) != 0
    assert not missing.exists()
    events = _save(tmp_path / "events.json", [{"provider": "mock", "usage": {"input_tokens": 100, "cache_read_tokens": 90}}])
    assert cli.main(["dashboard", str(events), "--output", str(tmp_path / "dashboard.html")]) == 0
    assert "<html" in (tmp_path / "dashboard.html").read_text().lower()
    assert cli.main(["metrics", str(events)]) == 0
    assert "cacheopt_" in capsys.readouterr().out


def test_weak_environment_key_and_malformed_json_fail_without_echoing_secrets(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    cli = _cli()
    event = tmp_path / "bad.json"
    event.write_text('{"secret": "raw-secret-canary" INVALID}', encoding="utf-8")
    monkeypatch.setenv("CACHEOPT_FINGERPRINT_KEY", "tiny")
    assert cli.main(["observe", str(event), "--database", str(tmp_path / "events.db")]) != 0
    assert cli.main(["normalize", str(event)]) != 0
    captured = capsys.readouterr()
    assert "raw-secret-canary" not in captured.out + captured.err


def test_offline_benchmark_is_explicitly_synthetic(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _cli().main(["benchmark"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["passed"] is True
    assert result["quality_delta"] == 0
    assert result["provenance"]["origin"] == "simulation"


def test_apply_rejects_colliding_output_paths_before_modifying_source(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    from cacheopt.scanner import audit

    target = tmp_path / "target"
    source = _project(target)
    before = source.read_bytes()
    report = audit(target)
    proposal = next(row for row in report["findings"] if row.get("proposal"))
    audit_path = _save(tmp_path / "audit.json", report)
    decisions = _save(tmp_path / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"],
        "decisions": [{"id": proposal["id"], "decision": "accept"}],
    })
    output = tmp_path / "result"
    assert _cli().main(["apply", str(target), "--audit", str(audit_path),
                        "--decisions", str(decisions), "--output", str(output),
                        "--html", str(output)]) != 0
    assert source.read_bytes() == before
    assert not (target / ".cacheopt").exists()


def test_snapshot_check_cannot_overwrite_prefix_or_approved_baseline(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    cli = _cli()
    monkeypatch.setenv("CACHEOPT_FINGERPRINT_KEY", "0123456789abcdef")
    prefix, candidate, baseline = [tmp_path / name for name in ("prefix", "candidate", "baseline")]
    prefix.write_bytes(b"private-snapshot-canary")
    assert cli.main(["snapshot", "create", str(prefix), "--output", str(candidate)]) == 0
    assert cli.main(["snapshot", "approve", str(candidate), "--output", str(baseline), "--reason", "reviewed"]) == 0
    saved = baseline.read_bytes()
    for output in (prefix, baseline):
        assert cli.main(["snapshot", "check", str(baseline), str(prefix), "--output", str(output)]) != 0
    assert prefix.read_bytes() == b"private-snapshot-canary"
    assert baseline.read_bytes() == saved


def test_changed_source_claim_blocks_accepted_operation_and_writes_results(
    tmp_path: Path,
) -> None:
    from cacheopt.common import utc_now
    from cacheopt.evidence import verification_template
    from cacheopt.scanner import audit

    target = tmp_path / "target"
    source = _project(target)
    before = source.read_bytes()
    report = audit(target)
    proposal = next(row for row in report["findings"] if row.get("proposal"))
    template = verification_template(list(dict.fromkeys(
        claim for row in report["findings"] for claim in row["evidence"]
    )))
    changed = next(row for row in template["records"] if row["claim_id"] in proposal["evidence"])
    now = utc_now()
    changed.update(checked_at=now, retrieved_at=now, source_status="changed-content",
                   retrieval_method="page_fetch", outcome="changed",
                   live_assertion="Synthetic test assessment: this rule changed.",
                   evidence_summary="Synthetic semantic assessment for the CLI gate test.",
                   assessed_by="test assessor", method="human-assessed", reason=None,
                   resolved_urls=changed["source_urls"], discrepancy="Synthetic rule mismatch.",
                   run_override="Regenerate the plan using the reviewed replacement rule.")
    audit_path = _save(tmp_path / "audit.json", report)
    verification = _save(tmp_path / "verification.json", template)
    decisions = _save(tmp_path / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"],
        "decisions": [{"id": proposal["id"], "decision": "accept"}],
    })
    output = tmp_path / "results.json"
    assert _cli().main(["apply", str(target), "--audit", str(audit_path),
                        "--decisions", str(decisions), "--verification", str(verification),
                        "--output", str(output)]) == 1
    result = json.loads(output.read_text())
    assert result["reason"] == "changed_source_invalidates_accepted_findings"
    assert proposal["id"] in result["invalidated_finding_ids"]
    assert source.read_bytes() == before
    assert not (target / ".cacheopt").exists()


def test_all_reference_commands_and_source_verification_template(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    cli = _cli()
    target = tmp_path / "target"
    _project(target)
    audit_path, verification = tmp_path / "audit.json", tmp_path / "verification.json"
    assert cli.main(["audit", str(target), "--output", str(audit_path)]) == 0
    assert cli.main(["verify", "template", str(audit_path), "--output", str(verification)]) == 0
    assert json.loads(verification.read_text())["records"]
    assert cli.main(["verify", "check", str(audit_path), str(verification)]) == 2
    capsys.readouterr()
    assert cli.main(["capabilities", "openai", "--model", "unknown-model"]) == 0
    assert json.loads(capsys.readouterr().out)["provider"] == "openai"
    assert cli.main(["guide", "openai", "--mode", "callback"]) == 0
    assert json.loads(capsys.readouterr().out)["mode"] == "callback"
    response = _save(tmp_path / "response.json", {"usage": {"prompt_tokens": 1000,
        "completion_tokens": 10, "prompt_tokens_details": {"cached_tokens": 800}}})
    assert cli.main(["normalize", str(response), "--provider", "openai"]) == 0
    assert json.loads(capsys.readouterr().out)["cache_read_tokens"] == 800


def test_live_options_require_live_flag_before_any_provider_call(
    capsys: pytest.CaptureFixture[str],
) -> None:
    assert _cli().main(["benchmark", "--model", "private-model-canary", "--allow-paid",
                        "--budget-usd", "0.1"]) != 0
    captured = capsys.readouterr()
    assert "private-model-canary" not in captured.out + captured.err


def test_dashboard_and_metrics_cannot_overwrite_source_database(tmp_path: Path) -> None:
    import sqlite3

    database = tmp_path / "observations.db"
    connection = sqlite3.connect(database)
    connection.execute("CREATE TABLE observations(id INTEGER PRIMARY KEY, record TEXT)")
    connection.execute("INSERT INTO observations VALUES (1, ?)", ('{"provider":"mock"}',))
    connection.commit()
    connection.close()
    before = database.read_bytes()
    for command in ("dashboard", "metrics"):
        assert _cli().main([command, str(database), "--output", str(database)]) != 0
        assert database.read_bytes() == before


def test_dashboard_closes_its_real_readonly_connection(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    import sqlite3

    database = tmp_path / "observations.db"
    real_connect = sqlite3.connect
    connection = real_connect(database)
    connection.execute("CREATE TABLE observations(id INTEGER PRIMARY KEY, record TEXT)")
    connection.commit()
    connection.close()
    opened: list[sqlite3.Connection] = []

    def retaining_connect(*args: Any, **kwargs: Any) -> sqlite3.Connection:
        connection = real_connect(*args, **kwargs)
        opened.append(connection)
        return connection

    monkeypatch.setattr(sqlite3, "connect", retaining_connect)
    assert _cli().main(["dashboard", str(database), "--output", str(tmp_path / "dashboard.html")]) == 0
    try:
        with pytest.raises(sqlite3.ProgrammingError):
            opened[0].execute("SELECT 1")
    finally:
        for connection in opened:
            connection.close()


def test_apply_artifacts_cannot_overwrite_any_audited_source(tmp_path: Path) -> None:
    from cacheopt.scanner import audit

    target = tmp_path / "target"
    source = _project(target)
    before = source.read_bytes()
    report = audit(target)
    proposal = next(row for row in report["findings"] if row.get("proposal"))
    audit_path = _save(tmp_path / "audit.json", report)
    decisions = _save(tmp_path / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"],
        "decisions": [{"id": proposal["id"], "decision": "accept"}],
    })
    for flag in ("--output", "--html"):
        assert _cli().main(["apply", str(target), "--audit", str(audit_path),
                            "--decisions", str(decisions), flag, str(source)]) != 0
        assert source.read_bytes() == before
        assert not (target / ".cacheopt").exists()


def test_snapshot_outputs_cannot_replace_key_or_create_over_approved_baseline(
    tmp_path: Path,
) -> None:
    cli = _cli()
    key, prefix, candidate, baseline = [tmp_path / name for name in ("key", "prefix", "candidate", "baseline")]
    key.write_bytes(b"0123456789abcdef")
    prefix.write_bytes(b"private-prefix-canary")
    create = ["snapshot", "create", str(prefix), "--key-file", str(key), "--output"]
    assert cli.main([*create, str(key)]) != 0
    assert key.read_bytes() == b"0123456789abcdef"
    assert cli.main([*create, str(candidate)]) == 0
    assert cli.main(["snapshot", "approve", str(candidate), "--output", str(baseline), "--reason", "reviewed"]) == 0
    approved = baseline.read_bytes()
    assert cli.main([*create, str(baseline)]) != 0
    assert baseline.read_bytes() == approved
    assert cli.main(["snapshot", "check", str(baseline), str(prefix), "--key-file", str(key),
                     "--output", str(key)]) != 0
    assert key.read_bytes() == b"0123456789abcdef"


def test_tampered_audit_claim_links_cannot_bypass_changed_source_gate(tmp_path: Path) -> None:
    from cacheopt.common import utc_now
    from cacheopt.evidence import verification_template
    from cacheopt.scanner import audit

    target = tmp_path / "target"
    source = _project(target)
    before = source.read_bytes()
    report = audit(target)
    proposals = [row for row in report["findings"] if row.get("proposal")]
    template = verification_template(list(dict.fromkeys(
        claim for row in report["findings"] for claim in row["evidence"]
    )))
    changed = next(row for row in template["records"] if row["claim_id"] in proposals[0]["evidence"])
    now = utc_now()
    changed.update(checked_at=now, retrieved_at=now, source_status="changed-content",
                   retrieval_method="page_fetch", outcome="changed",
                   live_assertion="Synthetic changed rule.", evidence_summary="Synthetic test assessment.",
                   assessed_by="test assessor", method="human-assessed", reason=None,
                   resolved_urls=changed["source_urls"], discrepancy="Synthetic mismatch.",
                   run_override="Regenerate the plan.")
    proposals[0]["evidence"] = []
    audit_path = _save(tmp_path / "audit.json", report)
    verification = _save(tmp_path / "verification.json", template)
    decisions = _save(tmp_path / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"],
        "decisions": [{"id": proposals[0]["id"], "decision": "accept"},
                      {"id": proposals[1]["id"], "decision": "reject"}],
    })
    assert _cli().main(["apply", str(target), "--audit", str(audit_path),
                        "--decisions", str(decisions), "--verification", str(verification)]) != 0
    assert source.read_bytes() == before
    assert not (target / ".cacheopt").exists()


@pytest.mark.parametrize("command", ["audit", "detect"])
def test_readonly_analysis_cannot_overwrite_existing_repository_files(
    tmp_path: Path, command: str,
) -> None:
    target = tmp_path / "target"
    source = _project(target)
    before = source.read_bytes()
    assert _cli().main([command, str(target), "--output", str(source)]) != 0
    assert source.read_bytes() == before


def test_applied_change_reports_journal_when_result_artifact_write_fails(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch,
) -> None:
    from cacheopt.scanner import audit

    cli = _cli()
    target = tmp_path / "target"
    source = _project(target)
    original = source.read_bytes()
    report = audit(target)
    proposal = next(row for row in report["findings"] if row.get("proposal"))
    audit_path = _save(tmp_path / "audit.json", report)
    decisions = _save(tmp_path / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"],
        "decisions": [{"id": proposal["id"], "decision": "accept"}],
    })

    def failed_artifact(*args: object) -> None:
        raise PermissionError("private-error-canary")

    monkeypatch.setattr(cli, "write_json", failed_artifact)
    assert cli.main(["apply", str(target), "--audit", str(audit_path), "--decisions", str(decisions)]) != 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "applied"
    assert result["artifact_status"] == "incomplete"
    assert "private-error-canary" not in json.dumps(result)
    assert Path(result["journal_path"]).is_file()
    assert cli.main(["rollback", str(target), result["journal_path"]]) == 0
    assert source.read_bytes() == original


def test_gateway_interrupt_closes_real_server_and_observer(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    from http.server import HTTPServer

    from cacheopt import gateway
    from cacheopt.observer import Observer

    real_make_server = gateway.make_server
    servers: list[HTTPServer] = []
    observers: list[Observer] = []
    monkeypatch.setenv("CACHEOPT_FINGERPRINT_KEY", "0123456789abcdef")
    monkeypatch.setenv("CACHEOPT_PROXY_TOKEN", "private-local-token-canary")
    monkeypatch.setenv("CACHEOPT_UPSTREAM_TOKEN", "private-upstream-token-canary")

    def interrupted_server(upstream: str, observer: Observer, host: str, port: int) -> HTTPServer:
        server = real_make_server(upstream, observer, host=host, port=port)
        servers.append(server)
        observers.append(observer)

        def interrupt() -> None:
            raise KeyboardInterrupt

        monkeypatch.setattr(server, "serve_forever", interrupt)
        return server

    monkeypatch.setattr(gateway, "make_server", interrupted_server)
    assert _cli().main(["gateway", "--upstream", "http://127.0.0.1:4000", "--port", "0",
                        "--database", str(tmp_path / "events.db")]) == 130
    assert servers[0].socket.fileno() == -1
    assert observers[0].stats()["closed"] == 1


def test_default_output_link_back_into_target_is_rejected(tmp_path: Path) -> None:
    target = tmp_path / "target"
    _project(target)
    outside = tmp_path / "target-cacheopt"
    try:
        outside.symlink_to(target, target_is_directory=True)
    except OSError:
        pytest.skip("Directory symlink creation unavailable; linked default path not exercised.")
    before = set(target.rglob("*"))
    assert _cli().main(["optimize", str(target)]) != 0
    assert set(target.rglob("*")) == before


def test_dashboard_cannot_overwrite_hardlinked_input(tmp_path: Path) -> None:
    events = _save(tmp_path / "events.json", [])
    alias = tmp_path / "alias.json"
    os.link(events, alias)
    assert _cli().main(["dashboard", str(events), "--output", str(alias)]) != 0
    assert events.read_text() == "[]"


def test_scope_outside_observer_boundary_is_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setenv("CACHEOPT_FINGERPRINT_KEY", "0123456789abcdef")
    prefix = tmp_path / "prefix"
    prefix.write_bytes(b"private-prefix-canary")
    for scope in ("", "x" * 257):
        assert _cli().main(["snapshot", "create", str(prefix), "--scope", scope,
                            "--output", str(tmp_path / "candidate")]) != 0


def test_partial_import_is_nonzero(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str],
) -> None:
    monkeypatch.setenv("CACHEOPT_FINGERPRINT_KEY", "0123456789abcdef")
    malformed = _save(tmp_path / "event.json", {
        "provider": "mock", "usage": {"cache_read_tokens": False},
    })
    assert _cli().main(["observe", str(malformed), "--database", str(tmp_path / "events.db")]) != 0
    result = json.loads(capsys.readouterr().out)
    assert result["status"] == "incomplete"
    assert result["stats"]["parse_errors"] == 1


def test_cache_regression_uses_native_weighted_total_and_keeps_missing_records(
    tmp_path: Path, capsys: pytest.CaptureFixture[str],
) -> None:
    from cacheopt.usage import normalize_usage

    cli = _cli()
    records = [normalize_usage({"usage": {"prompt_tokens": 1000, "completion_tokens": 10,
        "prompt_tokens_details": {"cached_tokens": cached}}}, provider="openai",
        usage_format="openai_chat", provenance="synthetic") for cached in (0, 800)]
    data = _save(tmp_path / "cache.json", {"records": records})
    command = ["regression", "cache", str(data), "--minimum-hit-rate"]
    assert cli.main([*command, "0.4"]) == 0
    result = json.loads(capsys.readouterr().out)
    assert result["cache_hit_rate"] == 0.4
    assert result["sample_count"] == 2
    assert cli.main([*command, "0.41"]) == 1
    capsys.readouterr()
    _save(data, {"records": [*records, {}]})
    assert cli.main([*command, "0.4"]) == 2
    result = json.loads(capsys.readouterr().out)
    assert result["cache_hit_rate"] is None
    assert result["sample_count"] == 3
    assert result["missing_count"] == 1
