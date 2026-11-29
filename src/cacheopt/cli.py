"""Standalone local workflows; optimization always stops at a review boundary."""
from __future__ import annotations

import argparse
import json
import os
import secrets
import sqlite3
import sys
import uuid
from contextlib import closing
from pathlib import Path
from typing import Any

from . import (
    benchmark,
    capabilities,
    dashboard,
    evidence,
    prefix,
    regression,
    routing,
    scanner,
    transform,
)
from .common import read_json, utc_now, write_json
from .observer import Observer
from .reports import results_html, review_html
from .usage import normalize_usage


def _object(value: object) -> dict[str, Any]:
    if not isinstance(value, dict):
        raise ValueError("Expected a JSON object.")
    return value


def _rows(value: object, field: str = "records") -> list[dict[str, Any]]:
    if isinstance(value, dict):
        value = value.get(field)
    if not isinstance(value, list) or not all(isinstance(row, dict) for row in value):
        raise ValueError("Expected a JSON array of objects.")
    return value


def _emit(value: object, output: Path | None = None) -> None:
    if output is None:
        print(json.dumps(value, indent=2, ensure_ascii=True, allow_nan=False))
    else:
        write_json(output, value)


def _text(value: str, output: Path | None) -> None:
    if output is None:
        print(value)
    else:
        output.parent.mkdir(parents=True, exist_ok=True)
        output.write_text(value, encoding="utf-8")


def _claims(report: dict[str, Any]) -> list[str]:
    return list(dict.fromkeys(
        claim for finding in _rows(report.get("findings", []))
        for claim in finding.get("evidence", []) if isinstance(claim, str)
    ))


def _verification(report: dict[str, Any], path: Path | None) -> dict[str, Any]:
    supplied = read_json(path) if path else report.get("source_verification", {"records": []})
    envelope = dict(supplied) if isinstance(supplied, dict) else {"records": supplied}
    envelope["findings"] = report.get("findings", [])
    return evidence.validate_verification(envelope, _claims(report))


def _directory(root: Path) -> Path:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("Repository must be a directory.")
    return root


def _outside(root: Path) -> Path:
    output = root.parent / (root.name + "-cacheopt") / uuid.uuid4().hex
    if output.resolve().is_relative_to(root.resolve()):
        raise ValueError("Default artifact directory resolves inside target; set an external path.")
    return output


def _protect(output: Path | None, *inputs: Path | None) -> None:
    if output is None:
        return
    for source in inputs:
        if source is not None and (
            output.resolve() == source.resolve()
            or output.exists() and source.exists() and output.samefile(source)
        ):
            raise ValueError("Output cannot replace an input, workspace key or another artifact.")


def _root_output(root: Path, output: Path | None) -> None:
    if output is not None and output.exists() and output.resolve().is_relative_to(root):
        raise ValueError("Artifact output cannot replace an existing repository file.")


def _key(args: argparse.Namespace) -> bytes:
    if not args.scope or len(args.scope) > 256 or "\0" in args.scope:
        raise ValueError("Use a nonempty public scope of at most 256 characters without NUL.")
    key = args.key_file.read_bytes() if args.key_file else os.environ.get(
        "CACHEOPT_FINGERPRINT_KEY", ""
    ).encode("utf-8")
    if len(key) < 16:
        raise ValueError("Provide a workspace key of at least 16 bytes.")
    return key


def _events(path: Path) -> list[dict[str, Any]]:
    # Opening the file first prevents sqlite from creating a missing database.
    with path.open("rb") as stream:
        database = stream.read(16) == b"SQLite format 3\0"
    if not database:
        return _rows(read_json(path), "events")
    with closing(sqlite3.connect(path.resolve().as_uri() + "?mode=ro", uri=True)) as connection:
        rows = connection.execute("SELECT record FROM observations ORDER BY id").fetchall()
    return [_object(json.loads(row[0])) for row in rows]


def _keygen(path: Path) -> dict[str, Any]:
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(secrets.token_bytes(32))
    return {"status": "created", "key_file": str(path), "bytes": 32,
            "privacy": "Secret not printed. Restrict filesystem access and retain this workspace key."}


def _optimize(args: argparse.Namespace) -> int:
    root = _directory(args.root)
    report = scanner.audit(root)
    verification = evidence.verification_template(_claims(report))
    verification["findings"] = [{"id": row["id"], "evidence": row.get("evidence", [])}
                                for row in report["findings"]]
    report["source_verification"] = verification
    output = args.output_dir or _outside(root)
    output.mkdir(parents=True, exist_ok=False)
    write_json(output / "audit.json", report)
    write_json(output / "verification.json", verification)
    write_json(output / "decisions.json", {
        "schema_version": 1, "audit_id": report["audit_id"], "decisions": [],
    })
    _text(review_html(report), output / "review.html")
    _emit({"status": "review_required", "output_dir": str(output.resolve()),
           "audit_id": report["audit_id"], "findings": len(report["findings"]),
           "applied": False})
    return 0


def _apply(args: argparse.Namespace) -> int:
    root = _directory(args.root)
    output = args.output or _outside(root) / "results.json"
    html = args.html or output.with_suffix(".html")
    _protect(output, html, args.audit, args.decisions, args.verification)
    _protect(html, args.audit, args.decisions, args.verification)
    for path in (output, html):
        _root_output(root, path)
        if path.exists() and not path.is_file():
            raise ValueError("Output must name a file.")
        path.parent.mkdir(parents=True, exist_ok=True)
    report = _object(read_json(args.audit))
    decisions = _object(read_json(args.decisions))
    fresh = scanner.audit(root)
    current = {row["id"]: row for row in fresh["findings"]}
    findings = [current[row["id"]] for row in _rows(report.get("findings", []))
                if isinstance(row.get("id"), str) and row["id"] in current]
    for file in fresh["files"]:
        _protect(output, root / file["path"])
        _protect(html, root / file["path"])
    verification = _verification({**report, "findings": findings}, args.verification)
    invalidated = set(verification["invalidated_finding_ids"])
    accepted = {row["id"] for row in _rows(decisions.get("decisions", []))
                if row.get("decision") == "accept" and isinstance(row.get("id"), str)}
    result: dict[str, Any]
    if accepted & invalidated:
        result = {"status": "blocked", "reason": "changed_source_invalidates_accepted_findings",
                  "applied": [], "invalidated_finding_ids": sorted(accepted & invalidated)}
    elif not verification["valid"]:
        result = {"status": "blocked", "reason": "invalid_source_verification", "applied": []}
    else:
        result = transform.apply(report, decisions, root)
    result.update(audit_id=report.get("audit_id"), created_at=utc_now(),
                  findings=findings, source_verification=verification)
    try:
        write_json(output, result)
        _text(results_html(result), html)
    except (OSError, ValueError, TypeError, RecursionError) as error:
        _emit({**result, "artifact_status": "incomplete",
               "artifact_error_type": type(error).__name__,
               "hint": "Use the recorded journal path to inspect or roll back any applied changes."})
        return 2
    _emit({**result, "results_json": str(output), "results_html": str(html)})
    return 0 if result["status"] in {"applied", "no_changes"} else 1


def _snapshot(args: argparse.Namespace) -> int:
    action = args.snapshot_command
    if action == "create":
        if args.output.exists():
            raise ValueError("Create requires a new candidate path; approve is a separate command.")
        result = regression.snapshot(args.prefix.read_bytes(), _key(args), args.scope)
    elif action == "approve":
        if args.candidate.resolve() == args.output.resolve():
            raise ValueError("Keep candidate and approved baseline paths separate.")
        previous = _object(read_json(args.output)) if args.output.exists() else None
        result = regression.approve_snapshot(
            _object(read_json(args.candidate)), reason=args.reason, previous=previous,
            expected_previous_fingerprint=args.expected_previous_fingerprint,
        )
    else:
        if args.output and args.output.resolve() in {
            args.baseline.resolve(), args.prefix.resolve(),
        }:
            raise ValueError("A check cannot overwrite its prefix or approved baseline.")
        result = regression.compare_prefix(_object(read_json(args.baseline)),
                                           args.prefix.read_bytes(), _key(args), args.scope)
    _emit(result, args.output)
    return int(result.get("exit_code", 0))


def _observe(args: argparse.Namespace) -> int:
    key = _key(args)
    supplied = read_json(args.input)
    events = _rows(supplied, "events") if isinstance(supplied, list) or (
        isinstance(supplied, dict) and "events" in supplied
    ) else [_object(supplied)]
    prefix = args.prefix_file.read_bytes() if args.prefix_file else None
    observer = Observer(args.database, key)
    try:
        for event in events:
            event = {**event, "capture_surface": "import"}
            if prefix is not None:
                event.update(prefix=prefix, prefix_scope=args.scope)
            observer.capture(event)
        flushed = observer.flush()
    finally:
        observer.close()
    stats = observer.stats()
    complete = flushed and not (stats["dropped"] or stats["parse_errors"])
    _emit({"status": "recorded" if complete else "incomplete",
           "database": str(args.database), "stats": stats})
    return 0 if complete else 1


def _gateway(args: argparse.Namespace) -> int:
    from .gateway import make_server

    observer = Observer(args.database, _key(args))
    try:
        server = make_server(args.upstream, observer, host=args.host, port=args.port)
        try:
            _emit({"status": "serving", "host": args.host, "port": server.server_port,
                   "scope": "Trusted local development relay; interrupt to stop."})
            server.serve_forever()
        finally:
            server.server_close()
    finally:
        observer.close()
    return 0


def _dispatch(args: argparse.Namespace) -> int:
    command = args.command
    if command == "optimize":
        return _optimize(args)
    if command == "apply":
        return _apply(args)
    if command == "snapshot":
        return _snapshot(args)
    if command == "observe":
        return _observe(args)
    if command == "gateway":
        return _gateway(args)
    if command == "review":
        report = _object(read_json(args.audit))
        report["source_verification"] = _verification(report, args.verification)
        _text(review_html(report), args.output)
        return 0
    if command in {"dashboard", "metrics"}:
        events = _events(args.input)
        _text(dashboard.dashboard_html(events) if command == "dashboard"
              else dashboard.prometheus(events), args.output)
        return 0
    if command == "audit":
        root = _directory(args.root)
        _root_output(root, args.output)
        result = scanner.audit(root)
    elif command == "rollback":
        result = transform.rollback(args.journal, _directory(args.root))
    elif command == "capabilities":
        result = capabilities.capability(args.provider, args.model, args.endpoint) if (
            args.provider
        ) else capabilities.knowledge()
    elif command == "detect":
        root = _directory(args.root)
        _root_output(root, args.output)
        result = routing.detect_configuration(root)
    elif command == "guide":
        result = routing.integration_guide(args.provider, args.mode)
    elif command == "normalize":
        result = normalize_usage(read_json(args.input), args.provider, args.usage_format,
                                 args.provenance)
    elif command == "prefix":
        result = prefix.analyze_requests(
            _rows(read_json(args.input), "records"), args.minimum_stable_token_share
        )
    elif command == "keygen":
        result = _keygen(args.path)
    elif command == "benchmark":
        if not args.live and (args.model or args.allow_paid or args.budget_usd):
            raise ValueError("Provider options require explicit --live.")
        result = benchmark.run_live_benchmark(
            model=args.model, allow_paid=args.allow_paid, budget_usd=args.budget_usd,
            max_calls=args.max_calls,
        ) if args.live else benchmark.run_benchmark()
    elif command == "regression":
        cases = _rows(read_json(args.input), "cases" if args.regression_command == "quality"
                      else "records")
        result = regression.evaluate_quality(cases, args.max_quality_loss) if (
            args.regression_command == "quality"
        ) else regression.check_cache(cases, args.minimum_hit_rate)
    elif command == "verify":
        report = _object(read_json(args.audit))
        result = evidence.verification_template(_claims(report)) if (
            args.verify_command == "template"
        ) else _verification(report, args.records)
    else:
        raise ValueError("Unknown command.")
    _emit(result, getattr(args, "output", None))
    if command == "verify" and args.verify_command == "check":
        return 0 if result["complete"] else 2
    if command == "benchmark":
        return 0 if result.get("passed", result.get("status") == "completed") else 1
    if command == "prefix":
        return int(result["exit_code"])
    if command == "rollback":
        return 0 if result["status"] == "rolled_back" else 1
    return int(result.get("exit_code", 0))


def _output(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--output", type=Path, help="Write the result to this explicit path.")


def _identity(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--key-file", type=Path,
                        help="Raw workspace key; otherwise use CACHEOPT_FINGERPRINT_KEY (>=16 bytes).")
    parser.add_argument("--scope", default="local", help="Public HMAC scope shared with observations.")


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="cacheopt", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    for name in ("audit", "detect"):
        command = commands.add_parser(name)
        command.add_argument("root", type=Path)
        _output(command)
    optimize = commands.add_parser("optimize", help="Read-only audit and review artifacts; never applies.")
    optimize.add_argument("root", type=Path)
    optimize.add_argument("--output-dir", type=Path)
    for name in ("review", "apply"):
        command = commands.add_parser(name)
        if name == "apply":
            command.add_argument("root", type=Path)
            command.add_argument("--audit", required=True, type=Path)
            command.add_argument("--decisions", required=True, type=Path)
            command.add_argument("--html", type=Path)
        else:
            command.add_argument("audit", type=Path)
        command.add_argument("--verification", type=Path)
        _output(command)
    rollback = commands.add_parser("rollback")
    rollback.add_argument("root", type=Path)
    rollback.add_argument("journal", type=Path)
    _output(rollback)
    capability = commands.add_parser("capabilities")
    capability.add_argument("provider", nargs="?")
    capability.add_argument("--model")
    capability.add_argument("--endpoint", default="chat")
    _output(capability)
    guide = commands.add_parser("guide")
    guide.add_argument("provider")
    guide.add_argument("--mode", choices=("callback", "proxy", "messages"), default="callback")
    _output(guide)
    normalize = commands.add_parser("normalize")
    normalize.add_argument("input", type=Path)
    normalize.add_argument("--provider", default="unknown")
    normalize.add_argument("--usage-format", default="auto")
    normalize.add_argument("--provenance", default="unknown")
    _output(normalize)
    prefix_command = commands.add_parser("prefix", help="Analyze declared request-prefix stability.")
    prefix_subcommands = prefix_command.add_subparsers(dest="prefix_command", required=True)
    analyze = prefix_subcommands.add_parser("analyze")
    analyze.add_argument("input", type=Path, help="JSON array, or object containing a records array.")
    analyze.add_argument("--minimum-stable-token-share", type=float,
                         help="Fail CI when any adjacent pair falls below this caller-counted share.")
    _output(analyze)
    observe = commands.add_parser("observe")
    observe.add_argument("input", type=Path)
    observe.add_argument("--database", required=True, type=Path)
    observe.add_argument("--prefix-file", type=Path)
    _identity(observe)
    for name in ("dashboard", "metrics"):
        command = commands.add_parser(name)
        command.add_argument("input", type=Path, help="Existing observer SQLite DB or JSON event array.")
        _output(command)
    keygen = commands.add_parser("keygen")
    keygen.add_argument("path", type=Path)
    gateway = commands.add_parser("gateway", help="Trusted loopback-only development relay.")
    gateway.add_argument("--upstream", required=True)
    gateway.add_argument("--database", required=True, type=Path)
    gateway.add_argument("--host", default="127.0.0.1", choices=("127.0.0.1", "::1"))
    gateway.add_argument("--port", type=int, default=8765)
    _identity(gateway)
    snapshot = commands.add_parser("snapshot").add_subparsers(dest="snapshot_command", required=True)
    create = snapshot.add_parser("create")
    create.add_argument("prefix", type=Path)
    create.add_argument("--output", type=Path, required=True)
    _identity(create)
    approve = snapshot.add_parser("approve")
    approve.add_argument("candidate", type=Path)
    approve.add_argument("--output", required=True, type=Path)
    approve.add_argument("--reason", required=True)
    approve.add_argument("--expected-previous-fingerprint")
    check = snapshot.add_parser("check")
    check.add_argument("baseline", type=Path)
    check.add_argument("prefix", type=Path)
    _identity(check)
    _output(check)
    regress = commands.add_parser("regression").add_subparsers(dest="regression_command", required=True)
    for name in ("quality", "cache"):
        command = regress.add_parser(name)
        command.add_argument("input", type=Path)
        if name == "quality":
            command.add_argument("--max-quality-loss", type=float, default=0.0)
        else:
            command.add_argument("--minimum-hit-rate", type=float, required=True)
        _output(command)
    bench = commands.add_parser("benchmark")
    bench.add_argument("--live", action="store_true")
    bench.add_argument("--model")
    bench.add_argument("--allow-paid", action="store_true")
    bench.add_argument("--budget-usd")
    bench.add_argument("--max-calls", type=int, default=2)
    _output(bench)
    verify = commands.add_parser("verify").add_subparsers(dest="verify_command", required=True)
    for name in ("template", "check"):
        command = verify.add_parser(name)
        command.add_argument("audit", type=Path)
        if name == "check":
            command.add_argument("records", type=Path)
        _output(command)
    return parser


def main(argv: list[str] | None = None) -> int:
    """Return shell status without printing raw file, provider or exception contents."""
    args = _parser().parse_args(argv)
    try:
        inputs = [getattr(args, name, None) for name in (
            "input", "audit", "decisions", "records", "journal", "key_file", "prefix_file",
            "prefix", "baseline", "candidate", "verification",
        )]
        _protect(getattr(args, "output", None), *inputs)
        if args.command in {"observe", "gateway"}:
            _protect(args.database, *inputs)
        if args.command == "gateway" and not 0 <= args.port <= 65535:
            raise ValueError("Gateway port must be between 0 and 65535.")
        return _dispatch(args)
    except KeyboardInterrupt:
        print("Stopped; local resources closed.", file=sys.stderr)
        return 130
    except (OSError, ValueError, TypeError, KeyError, RecursionError, sqlite3.Error) as error:
        print(json.dumps({"status": "error", "error_type": type(error).__name__,
                          "hint": "Check command --help, input schema, paths, permissions and workspace key. "
                          "Exception details are redacted to protect input contents."}), file=sys.stderr)
        return 2
