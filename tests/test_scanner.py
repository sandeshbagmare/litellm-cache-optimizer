"""Read-only, redacted source analysis; none of these fixtures are imported."""

from __future__ import annotations

import hashlib
import json
from pathlib import Path
from typing import Any

import pytest


def scan(tmp_path: Path, source: str) -> dict[str, Any]:
    from cacheopt.scanner import audit

    (tmp_path / "app.py").write_bytes(source.encode("utf-8"))
    return audit(tmp_path)


def rules(report: dict[str, Any]) -> set[str]:
    return {item["rule_id"] for item in report["findings"]}


def test_sync_async_aliases_symbolic_order_and_no_target_execution(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import litellm as ll
from litellm import acompletion as ac
raise RuntimeError("MUST NEVER EXECUTE")
messages = [{"role": "system", "content": "PRIVATE_PROMPT_CANARY"},
            {"role": "user", "content": user_input}]
ll.completion(model="anthropic/example-model", messages=messages, api_key="SECRET_KEY_CANARY")
async def run():
    return await ac(model="openai/example-model", messages=messages, stream=True)
""",
    )
    assert len(report["call_sites"]) == 2
    first, second = report["call_sites"]
    assert first["provider"] == "anthropic"
    assert [m["role"] for m in first["messages"]["order"]] == ["system", "user"]
    assert first["messages"]["order"][0]["segments"][0]["stability"] == "stable"
    assert first["messages"]["order"][1]["segments"][0]["stability"] == "unresolved"
    assert second["async"] and second["flow"]["awaited"] and second["flow"]["stream"]
    encoded = json.dumps(report)
    assert "PRIVATE_PROMPT_CANARY" not in encoded
    assert "SECRET_KEY_CANARY" not in encoded
    assert str(tmp_path) not in encoded


def test_only_prompt_reachable_json_has_narrow_proposal_and_stable_ids(tmp_path: Path) -> None:
    source = """import json as js
from litellm import completion
unrelated = js.dumps({"x": 1})
payload = {"b": 2, "a": 1}
text = js.dumps(payload)
completion(model="openai/model", messages=[{"role":"user", "content":text}])
"""
    report = scan(tmp_path, source)
    findings = [f for f in report["findings"] if f.get("proposal")]
    assert len(findings) == 1
    finding = findings[0]
    assert finding["proposal"] == {"operation": "json_sort_keys", "line": 5, "column": 7}
    assert finding["file_sha256"] == hashlib.sha256(source.encode()).hexdigest()
    assert finding["risk"] == "review"
    assert finding["evidence"]
    again = scan(tmp_path, source)
    assert report["audit_id"] == again["audit_id"]
    assert [f["id"] for f in report["findings"]] == [f["id"] for f in again["findings"]]
    assert (tmp_path / "app.py").read_text(encoding="utf-8") == source


@pytest.mark.parametrize(
    "expr",
    [
        "js.dumps(data, **options)",
        'js.dumps({1: "value"})',
        'js.dumps({"x": runtime_value})',
        'js.dumps({"x": 1}, sort_keys=True)',
    ],
)
def test_json_ambiguity_never_creates_a_proposal(tmp_path: Path, expr: str) -> None:
    report = scan(
        tmp_path,
        f"""import json as js
from litellm import completion
completion(messages=[{{"role":"user", "content":{expr}}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


def test_timestamp_random_history_keys_and_tools_findings_are_advisory(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import datetime as dt
import uuid
import random
from litellm import completion
messages = [{"role":"system", "content":f"time {dt.datetime.now()}"}] + history
tools = [{"type":"function", "function":{"name":"PRIVATE_TOOL", "parameters":{}}}]
random.shuffle(tools)
completion(model="openai/model", messages=messages, tools=tools, prompt_cache_key=str(uuid.uuid4()))
""",
    )
    assert {
        "dynamic_timestamp",
        "dynamic_random",
        "history_mutation",
        "reordered_tools",
        "unstable_cache_key",
    } <= rules(report)
    assert all(not f.get("proposal") for f in report["findings"])
    assert report["call_sites"][0]["tools"]["ordering"] == "reordered"
    assert "PRIVATE_TOOL" not in json.dumps(report)


def test_router_wrapper_configuration_and_flow_are_explicit(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """from litellm import Router
router = Router(model_list=[{"model_name":"deployment-a", "litellm_params":{"model":"anthropic/model", "api_key":"SECRET_CONFIG"}}])
def ask(messages, **kwargs):
    for attempt in range(2):
        try:
            return router.completion(model="deployment-a", messages=messages)
        except Exception:
            pass
ask([{"role":"user", "content":"PRIVATE_TEXT"}], cache_control={"type":"ephemeral"})
""",
    )
    assert len(report["call_sites"]) == 2
    router_call, wrapper_call = report["call_sites"]
    assert router_call["provider"] == "anthropic"
    assert router_call["model"] == "anthropic/model"
    assert router_call["flow"]["loop"] and router_call["flow"]["exception_branch"]
    assert wrapper_call["kind"] == "wrapper"
    assert wrapper_call["wrapper"]["accepts_kwargs"]
    assert not wrapper_call["wrapper"]["forwards_kwargs"]
    assert "wrapper_forwarding" in rules(report)
    assert "SECRET_CONFIG" not in json.dumps(report)


def test_import_shadowing_and_unrelated_completion_are_not_litellm(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import litellm as ll
from litellm import completion
def use(completion):
    completion(messages=[])
ll = other_client
ll.completion(messages=[])
completion = other_function
completion(messages=[])
""",
    )
    assert report["call_sites"] == []


def test_explicit_markers_and_ttl_order_are_scoped_without_model_guesses(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """from litellm import completion
completion(model="openai/unknown", messages=[], prompt_cache_options={"mode":"explicit"})
completion(model="anthropic/unknown", messages=[
 {"role":"system", "content":[{"type":"text", "text":"PRIVATE", "cache_control":{"type":"ephemeral", "ttl":"5m"}}]},
 {"role":"user", "content":[{"type":"text", "text":"PRIVATE", "cache_control":{"type":"ephemeral", "ttl":"1h"}}]}])
completion(model="unknown-vendor-model", messages=[])
""",
    )
    assert {"missing_cache_markers", "ttl_order"} <= rules(report)
    assert report["call_sites"][-1]["provider"] == "unknown"
    assert all("minimum_tokens" not in c for c in report["call_sites"])


def test_inventory_excludes_hidden_build_virtualenvs_and_records_existing_policy(
    tmp_path: Path,
) -> None:
    from cacheopt.scanner import audit

    for directory in (".hidden", "venv", "build", "dist", "node_modules"):
        target = tmp_path / directory
        target.mkdir()
        (target / "bad.py").write_text("import litellm; litellm.completion(messages=[])")
    (tmp_path / "tests").mkdir()
    (tmp_path / "tests/test_app.py").write_text("import pytest\ndef test_ok(): assert True\n")
    (tmp_path / ".github/workflows").mkdir(parents=True)
    (tmp_path / ".github/workflows/ci.yml").write_text("run: pytest --cov --cov-fail-under=82\n")
    (tmp_path / "pyproject.toml").write_text(
        '[tool.pytest.ini_options]\naddopts = "--cov=app --cov-fail-under=82"\n[tool.coverage.run]\nbranch = true\n'
    )
    report = audit(tmp_path)
    assert report["call_sites"] == []
    assert report["test_conventions"]["frameworks"] == ["pytest"]
    assert report["test_conventions"]["test_files"] == ["tests/test_app.py"]
    assert report["test_conventions"]["ci"] == [".github/workflows/ci.yml"]
    assert report["test_conventions"]["coverage"]["thresholds"] == [82]
    assert {f["path"] for f in report["files"]} == {
        "tests/test_app.py",
        "pyproject.toml",
        ".github/workflows/ci.yml",
    }


def test_malformed_unpacked_and_large_sources_are_explicit_gaps(tmp_path: Path) -> None:
    from cacheopt.scanner import audit

    (tmp_path / "bad.py").write_text("def invalid(:\n")
    (tmp_path / "large.py").write_text("#" * (2_000_001))
    (tmp_path / "app.py").write_text("from litellm import completion\ncompletion(**request)\n")
    report = audit(tmp_path)
    assert {"parse_error", "source_limit", "unresolved_request"} <= rules(report)
    assert report["call_sites"][0]["unresolved"]
    assert not any(f.get("proposal") for f in report["findings"])


@pytest.mark.parametrize(
    "setup",
    [
        'data = {"b":2, "a":1}\nother = data\nother["c"] = 3',
        'data = {"b":2, "a":1}\nchange(data)',
        'data = {"b":2, "a":1}\nif flag:\n    data = runtime_data',
        'data = {"b":2, "a":1}\nfor item in rows:\n    data = {"c":3}',
        'data = {"b":2, "a":1}\ntry:\n    data = {"c":3}\nexcept Exception:\n    data = runtime_data',
    ],
)
def test_mutation_aliases_and_alternative_values_block_proposals(
    tmp_path: Path, setup: str
) -> None:
    report = scan(
        tmp_path,
        f"""import json
from litellm import completion
{setup}
completion(messages=[{{"role":"user", "content":json.dumps(data)}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])
    assert "unresolved_request" in rules(report)


def test_conditional_expression_does_not_propose_one_alternative(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import json
from litellm import completion
text = json.dumps({"b":2, "a":1}) if flag else other_text
completion(messages=[{"role":"user", "content":text}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


def test_global_values_inside_deferred_function_remain_unresolved(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import json
from litellm import completion
data = {"b":2, "a":1}
def invoke():
    completion(messages=[{"role":"user", "content":json.dumps(data)}])
data = runtime_data
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


def test_scope_wide_shadow_and_conditional_import_ambiguity(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """from litellm import completion
def no_call():
    completion(messages=[])
    completion = another_function
try:
    from litellm import acompletion as maybe
except ImportError:
    maybe = other_function
maybe(messages=[])
""",
    )
    assert report["call_sites"] == []


def test_unrelated_kwargs_call_does_not_claim_wrapper_forwarding(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """from litellm import completion
def ask(messages, **kwargs):
    log(**kwargs)
    return completion(messages=messages)
ask(messages)
""",
    )
    assert report["call_sites"][-1]["wrapper"]["forwards_kwargs"] is False


def test_malformed_ttl_is_unresolved_and_not_a_scanner_crash(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """from litellm import completion
completion(model="anthropic/model", messages=[{"role":"user", "content":[{"type":"text", "text":"PRIVATE", "cache_control":{"type":"ephemeral", "ttl":{"unexpected":"PRIVATE"}}}]}])
""",
    )
    assert "ttl_value" in rules(report)
    assert "PRIVATE" not in json.dumps(report)


def test_unicode_bom_crlf_and_json_alias_column_are_source_bytes(tmp_path: Path) -> None:
    from cacheopt.scanner import audit

    raw = (
        '\ufeffimport json as js\r\nfrom litellm import completion\r\nx="é"; completion(messages=[{"role":"user", "content":js.dumps({"b":2,"a":1})}])\r\n'
    ).encode()
    (tmp_path / "app.py").write_bytes(raw)
    report = audit(tmp_path)
    proposed = [f for f in report["findings"] if f.get("proposal")]
    assert len(proposed) == 1
    assert proposed[0]["file_sha256"] == hashlib.sha256(raw).hexdigest()
    assert proposed[0]["proposal"]["column"] == 55
    assert (tmp_path / "app.py").read_bytes() == raw


def test_large_shared_local_structure_remains_bounded(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import json
from litellm import completion
d = {"a":1}
"""
        + "\n".join('d = {"a": d, "b": d}' for _ in range(14))
        + """
completion(messages=[{"role":"user", "content":json.dumps(d)}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


@pytest.mark.parametrize(
    "mutation",
    [
        "alias = json\nalias.dumps = lambda payload: 'fixed'",
        "import json as alias\nalias.dumps = lambda payload: 'fixed'",
        "from json import dumps as saved\nalias = json\nalias.dumps = lambda payload: 'fixed'",
        "alias = json\nalias.dumps = lambda payload: 'fixed'\nimport json",
    ],
)
def test_shared_module_alias_mutation_blocks_serializer_proposals(
    tmp_path: Path, mutation: str
) -> None:
    report = scan(
        tmp_path,
        f"""import json
from litellm import completion
{mutation}
completion(messages=[{{"role":"user", "content":json.dumps({{"b":2,"a":1}})}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


@pytest.mark.parametrize(
    "mutation",
    [
        "alias = json\nsetattr(alias, 'dumps', lambda payload: 'fixed')",
        "patch(module=json)",
        "(json := replacement)",
        "exec(dynamic_code)",
    ],
)
def test_opaque_module_mutation_and_walrus_block_proposals(tmp_path: Path, mutation: str) -> None:
    report = scan(
        tmp_path,
        f"""import json
from litellm import completion
{mutation}
completion(messages=[{{"role":"user", "content":json.dumps({{"b":2,"a":1}})}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


@pytest.mark.parametrize(
    "option", ["cls=CustomEncoder", "default=converter", "ensure_ascii=runtime_value"]
)
def test_custom_or_unresolved_serializer_options_block_proposals(
    tmp_path: Path, option: str
) -> None:
    report = scan(
        tmp_path,
        f"""import json
from litellm import completion
completion(messages=[{{"role":"user", "content":json.dumps({{"b":2,"a":1}}, {option})}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


def test_linked_root_and_outside_sources_are_refused(tmp_path: Path) -> None:
    from cacheopt.scanner import audit

    inside = tmp_path / "inside"
    outside = tmp_path / "outside"
    inside.mkdir()
    outside.mkdir()
    (outside / "secret.py").write_text("import litellm; litellm.completion(messages=[])")
    try:
        (inside / "link.py").symlink_to(outside / "secret.py")
        (inside / "directory").symlink_to(outside, target_is_directory=True)
        (tmp_path / "linked-root").symlink_to(inside, target_is_directory=True)
    except OSError:
        pytest.skip("This Windows host does not permit test symbolic links.")
    assert audit(inside)["files"] == []
    with pytest.raises(ValueError, match="linked"):
        audit(tmp_path / "linked-root")


@pytest.mark.parametrize(
    "source",
    [
        'data={"b":2,"a":1}\nbox={"data":data}\nchange(box)\ncompletion(messages=[{"role":"user","content":json.dumps(data)}])',
        'data={"b":2,"a":1}\ncompletion(metadata=change(data),messages=[{"role":"user","content":json.dumps(data)}])',
        'with context() as json:\n    completion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}])',
        'with context() as json:\n    pass\ncompletion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}])',
        'invoke=lambda json: completion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}])',
        '[completion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}]) for json in clients]',
        '(completion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}]) for json in clients)',
        'data={"b":2,"a":1}\ndef f(ignore=change(data)):\n    pass\ncompletion(messages=[{"role":"user","content":json.dumps(data)}])',
        'data={"b":2,"a":1}\n@change(data)\ndef f():\n    pass\ncompletion(messages=[{"role":"user","content":json.dumps(data)}])',
        'data={"b":2,"a":1}\nclass C(make_base(data)):\n    pass\ncompletion(messages=[{"role":"user","content":json.dumps(data)}])',
    ],
)
def test_scope_and_evaluation_order_mutations_block_proposals(tmp_path: Path, source: str) -> None:
    report = scan(tmp_path, "import json\nfrom litellm import completion\n" + source + "\n")
    assert not any(f.get("proposal") for f in report["findings"])


def test_arbitrary_litellm_attribute_chain_is_not_a_proven_sdk_call(tmp_path: Path) -> None:
    report = scan(
        tmp_path,
        """import litellm
litellm.unrelated.object.completion(messages=[])
""",
    )
    assert report["call_sites"] == []


def test_in_memory_proposals_match_audit_without_creating_a_target(tmp_path: Path) -> None:
    from cacheopt.scanner import proposals_for_source

    source = b'import json\nfrom litellm import completion\ncompletion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}])\n'
    assert proposals_for_source("app.py", source) == [
        {"operation": "json_sort_keys", "line": 3, "column": 46}
    ]
    assert list(tmp_path.iterdir()) == []
    assert proposals_for_source("app.py", b"def invalid(:") == []
    assert proposals_for_source("tests/test_app.py", source) == []
    with pytest.raises(ValueError):
        proposals_for_source("../app.py", source)


@pytest.mark.parametrize(
    "binding",
    [
        "match replacement:\n    case json:\n        pass",
        "from custom_module import *",
        "def replace():\n    global json\n    json = replacement\nreplace()",
    ],
)
def test_unsupported_namespace_binding_stays_unresolved(tmp_path: Path, binding: str) -> None:
    report = scan(
        tmp_path,
        f"""import json
from litellm import completion
{binding}
completion(messages=[{{"role":"user","content":json.dumps({{"b":2,"a":1}})}}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


def test_local_module_shadowing_blocks_stdlib_serializer_assumption(tmp_path: Path) -> None:
    (tmp_path / "json.py").write_text("def dumps(payload): return 'fixed'\n")
    report = scan(
        tmp_path,
        """import json
from litellm import completion
completion(messages=[{"role":"user","content":json.dumps({"b":2,"a":1})}])
""",
    )
    assert not any(f.get("proposal") for f in report["findings"])


@pytest.mark.parametrize("name,section", [("setup.cfg", "tool:pytest"), ("tox.ini", "pytest")])
def test_existing_ini_test_conventions_are_inventoried(
    tmp_path: Path, name: str, section: str
) -> None:
    from cacheopt.scanner import audit

    (tmp_path / name).write_text(f"[{section}]\naddopts = --cov=app --cov-fail-under=75\n")
    conventions = audit(tmp_path)["test_conventions"]
    assert conventions["frameworks"] == ["pytest"]
    assert conventions["coverage"]["thresholds"] == [75]
