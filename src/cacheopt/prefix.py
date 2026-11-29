"""Content-free analysis of caller-segmented request prefixes.

The byte measurements use a deterministic JSON projection of declared segments.
They are not provider wire bytes, provider tokenization, cache eligibility, or a
cache-hit measurement. Raw values are compared in memory and never returned.
"""

from __future__ import annotations

import json
import math
import re
from typing import Any

_SAFE_LABELS = frozenset(
    {
        "system", "instructions", "tools", "messages", "examples", "repo_map",
        "readonly_files", "chat_files", "conversation", "history", "user_input",
        "current_turn", "tool_result", "schema", "dynamic", "unknown",
    }
)
_SAFE_PATH_PARTS = _SAFE_LABELS | frozenset(
    {"request", "input", "content", "role", "name", "function", "parameters", "items"}
)
_INDEX = re.compile(r"(?:0|[1-9][0-9]{0,5})\Z")


def _projection(segment: dict[str, Any]) -> bytes:
    try:
        return json.dumps(
            {"name": segment["name"], "path": segment["path"], "value": segment["value"]},
            ensure_ascii=False,
            allow_nan=False,
            separators=(",", ":"),
        ).encode("utf-8")
    except (TypeError, ValueError, UnicodeError, RecursionError) as error:
        raise ValueError("Segment values must be finite JSON data.") from error


def _validate(records: object) -> list[list[dict[str, Any]]]:
    if not isinstance(records, list) or len(records) < 2:
        raise ValueError("Provide at least two request records as a JSON array.")
    normalized: list[list[dict[str, Any]]] = []
    for record in records:
        if not isinstance(record, dict):
            raise ValueError("Each request record must be a JSON object.")
        segments = record.get("segments")
        if not isinstance(segments, list) or not segments:
            raise ValueError("Each request record must contain a nonempty segments array.")
        request_segments: list[dict[str, Any]] = []
        for segment in segments:
            if not isinstance(segment, dict):
                raise ValueError("Each segment must be a JSON object.")
            name = segment.get("name")
            path = segment.get("path")
            if not isinstance(name, str) or not name or len(name) > 80 or "\0" in name:
                raise ValueError("Each segment requires a short name.")
            if not isinstance(path, str) or not path.startswith("/") or len(path) > 256:
                raise ValueError("Each segment requires an absolute structural path.")
            if "value" not in segment:
                raise ValueError("Each segment requires a JSON value.")
            token_count = segment.get("token_count")
            if token_count is not None and (
                type(token_count) is not int or token_count < 0
            ):
                raise ValueError("token_count must be a nonnegative integer when supplied.")
            projected = _projection(segment)
            request_segments.append(
                {
                    "name": name,
                    "path": path,
                    "value": segment["value"],
                    "token_count": token_count,
                    "projection": projected,
                }
            )
        normalized.append(request_segments)
    return normalized


def _total_tokens(segments: list[dict[str, Any]]) -> int | None:
    counts = [segment["token_count"] for segment in segments]
    return sum(counts) if all(count is not None for count in counts) else None


def _common_bytes(first: list[bytes], second: list[bytes]) -> int:
    left = b"[" + b",".join(first) + b"]"
    right = b"[" + b",".join(second) + b"]"
    limit = min(len(left), len(right))
    index = 0
    while index < limit and left[index] == right[index]:
        index += 1
    return index


def _safe_divergence(segment: dict[str, Any], index: int) -> dict[str, Any]:
    name = segment["name"]
    result: dict[str, Any] = {
        "index": index,
        "label": name if name in _SAFE_LABELS else "segment",
    }
    parts = segment["path"].split("/")[1:]
    if parts and all(part in _SAFE_PATH_PARTS or _INDEX.fullmatch(part) for part in parts):
        result["path"] = segment["path"]
    return result


def analyze_requests(
    records: object,
    minimum_stable_token_share: float | None = None,
) -> dict[str, Any]:
    """Compare adjacent requests and report their stable declared segment prefix.

    Token shares are computed only from caller-supplied token counts. Segment
    names and paths are treated as private input and are omitted unless they are
    from a small structural allowlist. Request values are never returned.
    """
    if minimum_stable_token_share is not None:
        invalid_threshold = isinstance(minimum_stable_token_share, bool) or not isinstance(
            minimum_stable_token_share, (int, float)
        )
        if not invalid_threshold:
            invalid_threshold = not 0 <= minimum_stable_token_share <= 1
        if not invalid_threshold and isinstance(minimum_stable_token_share, float):
            invalid_threshold = not math.isfinite(minimum_stable_token_share)
        if invalid_threshold:
            raise ValueError("Minimum stable token share must be a finite number from 0 to 1.")
    requests = _validate(records)
    comparisons: list[dict[str, Any]] = []
    for index in range(len(requests) - 1):
        previous = requests[index]
        current = requests[index + 1]
        common_segments = 0
        while (
            common_segments < len(previous)
            and common_segments < len(current)
            and previous[common_segments]["projection"] == current[common_segments]["projection"]
        ):
            common_segments += 1

        divergence = (
            _safe_divergence(current[common_segments], common_segments)
            if common_segments < len(current)
            else None
        )
        stable_tokens = _total_tokens(current[:common_segments])
        prompt_tokens = _total_tokens(current)
        share = (
            stable_tokens / prompt_tokens
            if stable_tokens is not None and prompt_tokens not in (None, 0)
            else None
        )
        if share is not None:
            token_status = "available"
        elif prompt_tokens == 0:
            token_status = "zero_prompt_tokens"
        else:
            token_status = "token_counts_not_supplied_for_required_segments"

        outcome = "analyzed"
        if minimum_stable_token_share is not None:
            if share is None:
                outcome = "inconclusive"
            elif share < minimum_stable_token_share:
                outcome = "fail"
            else:
                outcome = "pass"
        comparisons.append(
            {
                "from_request": index + 1,
                "to_request": index + 2,
                "common_segments": common_segments,
                "first_divergent_segment": divergence,
                "stable_segment_projection_bytes": sum(
                    len(segment["projection"]) for segment in current[:common_segments]
                ),
                "longest_common_prefix_bytes": _common_bytes(
                    [segment["projection"] for segment in previous],
                    [segment["projection"] for segment in current],
                ),
                "stable_prefix_tokens": stable_tokens,
                "current_prompt_tokens": prompt_tokens,
                "cacheable_token_share": share,
                "token_share_status": token_status,
                "status": outcome,
            }
        )

    if minimum_stable_token_share is None:
        status = "analyzed"
        passed = True
        exit_code = 0
    elif any(row["status"] == "fail" for row in comparisons):
        status = "fail"
        passed = False
        exit_code = 1
    elif any(row["status"] == "inconclusive" for row in comparisons):
        status = "inconclusive"
        passed = False
        exit_code = 2
    else:
        status = "pass"
        passed = True
        exit_code = 0
    return {
        "schema_version": 1,
        "status": status,
        "passed": passed,
        "exit_code": exit_code,
        "method": "caller_segmented_json_projection_v1",
        "request_count": len(requests),
        "minimum_stable_token_share": minimum_stable_token_share,
        "comparisons": comparisons,
        "privacy": "Raw values are not returned; caller-supplied labels are allowlisted before display.",
        "limitations": [
            "Projection bytes are not provider wire bytes or tokenization.",
            "Token counts are caller-supplied and are not provider cache eligibility or usage.",
            "Stable prefixes do not establish provider cache hits, writes, cost, or latency.",
        ],
    }
