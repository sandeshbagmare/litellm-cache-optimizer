"""Publish one structured bot-owned staleness issue per calendar month."""

from __future__ import annotations

import argparse
import http.client
import json
import os
import re
from collections.abc import Callable
from datetime import UTC
from pathlib import Path
from typing import Any

from cacheopt.common import read_json

from .staleness import timestamp

API = Callable[[str, str, dict[str, Any] | None], tuple[int, Any]]
MARKER_PREFIX = "<!-- cacheopt-staleness:"


def github_api(token: str) -> API:
    """A fixed API origin; never redirect authorization or include exception bodies."""
    if not token or any(ord(c) < 33 or ord(c) == 127 for c in token):
        raise ValueError("Issue publication requires the workflow token")

    def request(method: str, path: str, payload: dict[str, Any] | None) -> tuple[int, Any]:
        if not path.startswith("/repos/") or method not in {"GET", "POST", "PATCH"}:
            raise ValueError("Rejected GitHub API operation")
        connection = http.client.HTTPSConnection("api.github.com", timeout=20)
        try:
            connection.request(
                method,
                path,
                body=json.dumps(payload) if payload is not None else None,
                headers={
                    "Authorization": "Bearer " + token,
                    "Accept": "application/vnd.github+json",
                    "Content-Type": "application/json",
                    "X-GitHub-Api-Version": "2022-11-28",
                    "User-Agent": "cacheopt-staleness",
                },
            )
            response = connection.getresponse()
            body = response.read(2_000_001)
            if len(body) > 2_000_000:
                raise ValueError("Issue publication response exceeded bounds")
            if not 200 <= response.status < 300:
                return response.status, None
            return response.status, json.loads(body)
        except (OSError, http.client.HTTPException, json.JSONDecodeError) as exc:
            raise ValueError("Issue publication transport failed") from exc
        finally:
            connection.close()

    return request


def publish(report: dict[str, Any], repository: str, run_id: str, *, api: API) -> dict[str, Any]:
    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository) or not re.fullmatch(
        r"[0-9]+", run_id
    ):
        raise ValueError("Invalid workflow repository or run identity")
    month = timestamp(report["checked_at"]).astimezone(UTC).strftime("%Y-%m")
    marker = MARKER_PREFIX + month + " -->"
    counts = report.get("counts", {})
    if not isinstance(counts, dict):
        raise ValueError("Invalid staleness counts")
    safe_counts = {
        key: value
        for key, value in counts.items()
        if isinstance(key, str)
        and re.fullmatch(r"[a-z_]{1,32}", key)
        and isinstance(value, int)
        and not isinstance(value, bool)
        and 0 <= value <= 256
    }
    affected = sorted(
        {
            claim_id
            for row in report.get("sources", [])
            if isinstance(row, dict)
            and row.get("source_status") not in ("unchanged", "validator_unchanged")
            for claim_id in row.get("claim_ids", [])
            if isinstance(claim_id, str) and re.fullmatch(r"[A-Z][A-Z0-9_]{0,79}", claim_id)
        }
    )
    run_url = f"https://github.com/{repository}/actions/runs/{run_id}"
    body = "\n".join(
        [
            marker,
            f"Monthly source observations: **{month}**.",
            "",
            "This checks source availability and representation changes. Every claim remains "
            "unverified until a complete owner research refresh; content drift is a research lead.",
            "",
            *[f"- {key}: {value}" for key, value in sorted(safe_counts.items())],
            "",
            "Affected canonical claims (up to256): " + (", ".join(affected[:256]) or "none"),
            "",
            f"Workflow and source-staleness JSON artifact: {run_url}",
            "",
            "Run the maintainer/REFRESH.md procedure with at least twelve actual research agents. "
            "The successful-refresh date has not been advanced by this check.",
        ]
    )
    number: int | None = None
    # Pagination is bounded; refuse to guess there is no matching issue beyond this boundary.
    for page in range(1, 11):
        status, rows = api(
            "GET", f"/repos/{repository}/issues?state=all&per_page=100&page={page}", None
        )
        if status != 200 or not isinstance(rows, list):
            raise ValueError("Issue publication listing failed")
        for row in rows:
            if (
                isinstance(row, dict)
                and "pull_request" not in row
                and row.get("user", {}).get("type") == "Bot"
                and row.get("user", {}).get("login") == "github-actions[bot]"
                and marker in (row.get("body") or "")
                and isinstance(row.get("number"), int)
            ):
                number = row["number"]
                break
        if number is not None or len(rows) < 100:
            break
    else:
        raise ValueError("Issue publication listing limit reached; manual triage required")
    payload = {"title": f"Cache source staleness review: {month}", "body": body}
    if number is not None:
        payload["state"] = "open"
    status, issue = api(
        "PATCH" if number is not None else "POST",
        f"/repos/{repository}/issues" + (f"/{number}" if number is not None else ""),
        payload,
    )
    if (
        status != (200 if number is not None else 201)
        or not isinstance(issue, dict)
        or not isinstance(issue.get("number"), int)
        or issue.get("html_url") != f"https://github.com/{repository}/issues/{issue['number']}"
    ):
        raise ValueError("Issue publication failed")
    return {"action": "updated" if number is not None else "created", "url": issue["html_url"]}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--report", type=Path, required=True)
    args = parser.parse_args()
    try:
        if os.environ.get("GITHUB_SERVER_URL", "https://github.com") != "https://github.com":
            raise ValueError("Only the reviewed GitHub.com API origin is supported")
        result = publish(
            read_json(args.report),
            os.environ.get("GITHUB_REPOSITORY", ""),
            os.environ.get("GITHUB_RUN_ID", ""),
            api=github_api(os.environ.get("GITHUB_TOKEN", "")),
        )
        print(json.dumps(result))
    except (OSError, ValueError, KeyError, TypeError):
        parser.exit(
            1, "Issue publication failed; check workflow permissions and Issues availability.\n"
        )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
