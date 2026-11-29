"""Bounded, unauthenticated primary-source probes; never semantic refreshes."""

from __future__ import annotations

import argparse
import http.client
import ipaddress
import json
import queue
import re
import socket
import ssl
import threading
import time
from collections import Counter
from collections.abc import Callable, Mapping
from datetime import datetime
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlsplit, urlunsplit

from cacheopt.common import digest, read_json, utc_now, write_json

Transport = Callable[[str, Mapping[str, str], float, int], tuple[int, dict[str, str], bytes]]
MAX_BYTES = 1_048_576
TIMEOUT = 8.0


def timestamp(value: str) -> datetime:
    """Require an explicit UTC offset; date-only strings are not assessments."""
    try:
        result = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except (TypeError, ValueError) as exc:
        raise ValueError("Invalid assessment timestamp") from exc
    if result.tzinfo is None:
        raise ValueError("Assessment timestamp requires a timezone")
    return result


def validate_url(url: str, allowed_hosts: set[str]) -> str:
    """Allow reviewed canonical HTTPS destinations, never credentials or local IPs."""
    try:
        parts = urlsplit(url)
        host = parts.hostname or ""
        if (
            parts.scheme != "https"
            or host not in allowed_hosts
            or parts.username is not None
            or parts.password is not None
            or parts.port not in (None, 443)
            or not re.fullmatch(r"[a-z0-9.-]+", host)
            or any(ord(c) < 33 or ord(c) == 127 for c in url)
        ):
            raise ValueError("Rejected source URL")
        # This is the sole query currently present in the reviewed canonical registry.
        if parts.query and parse_qsl(parts.query, keep_blank_values=True) != [
            ("generate-content", "true")
        ]:
            raise ValueError("Unreviewed source query")
        try:
            ipaddress.ip_address(host)
        except ValueError:
            pass
        else:
            raise ValueError("Literal IP sources are forbidden")
    except (TypeError, ValueError) as exc:
        raise ValueError("Rejected source URL") from exc
    return urlunsplit(("https", host, parts.path or "/", parts.query, ""))


def resolve_public(host: str, timeout: float) -> tuple[int, str]:
    """Bound DNS waiting and validate every answer before pinning one address."""
    results: queue.Queue[list[tuple[Any, ...]] | Exception] = queue.Queue(maxsize=1)

    def resolve() -> None:
        try:
            results.put(socket.getaddrinfo(host, 443, type=socket.SOCK_STREAM))
        except OSError as exc:
            results.put(exc)

    threading.Thread(target=resolve, daemon=True).start()
    try:
        addresses = results.get(timeout=timeout)
    except queue.Empty as exc:
        raise TimeoutError("DNS deadline exceeded") from exc
    if isinstance(addresses, Exception):
        raise OSError("DNS failed") from None
    if not addresses or any(not ipaddress.ip_address(row[4][0]).is_global for row in addresses):
        raise ValueError("Source must resolve exclusively to public addresses")
    return int(addresses[0][0]), str(addresses[0][4][0])


def https_get(
    url: str, headers: Mapping[str, str], timeout: float, max_bytes: int
) -> tuple[int, dict[str, str], bytes]:
    """Pin a public destination while TLS verifies the canonical hostname. No redirects/proxies."""
    parts = urlsplit(url)
    host = parts.hostname or ""
    deadline = time.monotonic() + timeout
    family, address = resolve_public(host, timeout)

    def remaining() -> float:
        left = deadline - time.monotonic()
        if left <= 0:
            raise TimeoutError("Source deadline exceeded")
        return left

    raw = socket.socket(family, socket.SOCK_STREAM)
    connection = http.client.HTTPSConnection(host, timeout=timeout)
    timer: threading.Timer | None = None
    try:
        raw.settimeout(remaining())
        raw.connect((address, 443))
        raw.settimeout(remaining())
        secured = ssl.create_default_context().wrap_socket(raw, server_hostname=host)
        connection.sock = secured

        def interrupt() -> None:
            try:
                secured.shutdown(socket.SHUT_RDWR)
            except OSError:
                pass
            secured.close()

        # A per-recv timeout alone permits an indefinitely slow trickle of bytes.
        timer = threading.Timer(remaining(), interrupt)
        timer.daemon = True
        timer.start()
        secured.settimeout(remaining())
        path = urlunsplit(("", "", parts.path or "/", parts.query, ""))
        connection.request("GET", path, headers=dict(headers))
        secured.settimeout(remaining())
        response = connection.getresponse()
        response_headers = {key.lower(): value for key, value in response.getheaders()}
        body = bytearray()
        if response.status == 200:
            while len(body) <= max_bytes:
                secured.settimeout(remaining())
                part = response.read1(min(65_536, max_bytes + 1 - len(body)))
                if not part:
                    break
                body.extend(part)
        return response.status, response_headers, bytes(body)
    finally:
        if timer is not None:
            timer.cancel()
        connection.close()
        raw.close()


def _validator(value: object) -> str | None:
    if isinstance(value, str) and len(value) <= 256 and all(32 <= ord(c) < 127 for c in value):
        return value
    return None


def probe(
    source: dict[str, Any],
    allowed_hosts: set[str],
    *,
    now: str | None = None,
    timeout: float = TIMEOUT,
    max_bytes: int = MAX_BYTES,
    transport: Transport | None = None,
) -> dict[str, Any]:
    if not 0 < timeout <= 30 or not 0 < max_bytes <= MAX_BYTES:
        raise ValueError("Source probe bounds exceeded")
    checked_at = now or utc_now()
    timestamp(checked_at)
    result: dict[str, Any] = {
        "id": source.get("id"),
        "claim_ids": source.get("claim_ids", []),
        "checked_at": checked_at,
        "retrieval_method": "https_pinned_ip",
        "source_status": "unreachable",
        "outcome": "unverified",
        "source_freshness": "unknown",
        "http_status": None,
        "content_digest": None,
    }
    try:
        url = validate_url(source["url"], allowed_hosts)
    except (KeyError, ValueError, TypeError):
        result["source_status"] = "rejected"
        return result
    result["url"] = url
    baseline = source.get("baseline") or {}
    prior = baseline.get("sha256")
    if not isinstance(prior, str) or not re.fullmatch(r"[a-f0-9]{64}", prior):
        prior = None
    headers = {"User-Agent": "cacheopt-maintainer-staleness/1", "Accept-Encoding": "identity"}
    for field, header in [("etag", "If-None-Match"), ("last_modified", "If-Modified-Since")]:
        value = _validator(baseline.get(field))
        if prior and value:
            headers[header] = value
    try:
        status, response_headers, body = (transport or https_get)(url, headers, timeout, max_bytes)
        result["http_status"] = status
        result["content_type"] = _validator(response_headers.get("content-type"))
        if status == 304:
            result["source_status"] = "validator_unchanged" if prior else "baseline_missing"
        elif 300 <= status < 400:
            result["source_status"] = "redirect_rejected"
        elif status in (404, 410):
            result["source_status"] = "missing"
        elif status == 429:
            result["source_status"] = "rate_limited"
        elif status in (401, 403):
            result["source_status"] = "blocked"
        elif status == 200:
            if len(body) > max_bytes:
                result["source_status"] = "oversized"
            elif any(
                token in body[:65_536].lower()
                for token in (b"verify you are human", b"cf-chl-", b"captcha", b"just a moment...")
            ):
                result["source_status"] = "blocked"
            elif response_headers.get("content-encoding", "identity").lower() != "identity":
                result["source_status"] = "unsupported_encoding"
            else:
                body.decode("utf-8", errors="strict")
                result["content_digest"] = digest(body)
                result["source_status"] = (
                    "baseline_missing"
                    if not prior
                    else "unchanged"
                    if prior == result["content_digest"]
                    else "changed"
                )
                result["etag"] = _validator(response_headers.get("etag"))
                result["last_modified"] = _validator(response_headers.get("last-modified"))
    except UnicodeDecodeError:
        result["source_status"] = "invalid_encoding"
    except (OSError, ValueError, http.client.HTTPException):
        # Exception text and redirect headers can contain attacker-controlled secrets.
        result["source_status"] = "unreachable"
    return result


def check(
    root: Path, *, now: str | None = None, transport: Transport | None = None
) -> dict[str, Any]:
    manifest = read_json(root / "maintainer/sources.json")
    registry = read_json(root / "knowledge/claims.json")
    sources = manifest["sources"]
    if not isinstance(sources, list) or len(sources) > 256:
        raise ValueError("Invalid source manifest bounds")
    checked_at = now or utc_now()
    observations = [
        probe(source, set(manifest["allowed_hosts"]), now=checked_at, transport=transport)
        for source in sources
    ]
    claims = {claim["id"] for claim in registry["claims"]}
    attempted = {
        (row.get("url"), claim_id)
        for row in observations
        for claim_id in row["claim_ids"]
        if row.get("url")
    }
    covered = {
        claim["id"]
        for claim in registry["claims"]
        if claim["sources"]
        and all(
            (source["url"].split("#", 1)[0], claim["id"]) in attempted
            for source in claim["sources"]
        )
    }
    return {
        "schema_version": 1,
        "kind": "staleness_observations",
        "checked_at": checked_at,
        "semantic_refresh": False,
        "sources": observations,
        "counts": dict(Counter(row["source_status"] for row in observations)),
        "coverage": {
            "total_claims": len(claims),
            "covered_claims": len(covered),
            "missing_claim_ids": sorted(claims - covered),
        },
    }


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("."))
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    try:
        report = check(args.root)
        write_json(args.output, report)
        print(json.dumps({"counts": report["counts"], "coverage": report["coverage"]}))
    except (OSError, ValueError, KeyError, TypeError):
        parser.exit(1, "Staleness check failed; inspect local manifest and connectivity.\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
