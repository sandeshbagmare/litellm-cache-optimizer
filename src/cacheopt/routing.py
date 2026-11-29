"""Read-only routing evidence; static configuration never proves a final route.

The reviewed catalogue is a documentation subset, not a provider-support list.
Target modules and optional LiteLLM modules are never imported by this module.
"""
from __future__ import annotations

import ast
import io
import json
import os
import re
import tokenize
from importlib import metadata
from pathlib import Path
from typing import Any

from cacheopt.common import digest, safe_path, utc_now

_LIMIT = 2_000_000
_EXCLUDED = {"venv", "env", "node_modules", "__pycache__", "site-packages", "vendor",
             "build", "dist", "artifacts"}
_DOCS = "https://docs.litellm.ai/docs/"
_ENUM_URL = "https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/types/utils.py"
_JSON_URL = (
    "https://raw.githubusercontent.com/BerriAI/litellm/main/"
    "litellm/llms/openai_like/providers.json"
)
_REVIEWED: dict[str, tuple[str, list[str], str]] = {
    "anthropic": ("anthropic_messages", ["messages"],
                  "https://platform.claude.com/docs/en/api/messages"),
    "gemini": ("gemini_generate_content", ["generate_content"],
               "https://aistudio.google.com/api-reference/generate-content"),
    "bedrock": ("bedrock_converse", ["converse"],
                "https://docs.aws.amazon.com/bedrock/latest/APIReference/API_runtime_Converse.html"),
    "openai": ("openai_compatible", ["chat", "responses"],
               _DOCS + "providers/openai_compatible"),
}
_PROTOCOLS = {row[0] for row in _REVIEWED.values()} | {"openai_responses", "openai_chat"}
_ENDPOINTS = {endpoint for row in _REVIEWED.values() for endpoint in row[1]}
_METHODS = {"completion", "acompletion", "responses", "aresponses", "Router"}
_NATIVE = {"openai.OpenAI": ("openai", "openai_compatible"),
           "openai.AsyncOpenAI": ("openai", "openai_compatible"),
           "anthropic.Anthropic": ("anthropic", "anthropic_messages"),
           "anthropic.AsyncAnthropic": ("anthropic", "anthropic_messages")}


def _source(url: str, scope: str, **extra: object) -> dict[str, Any]:
    return {"url": url, "retrieved_at": "2026-11-29", "scope": scope,
            "confidence": "high_for_documented_interface", "live_tested": False, **extra}


def _identifier(value: object, *, model: bool = False) -> str | None:
    if not isinstance(value, str) or "://" in value or value.startswith("os.environ/"):
        return None
    pattern = r"[A-Za-z0-9][A-Za-z0-9._:/-]{0,255}" if model else r"[\w.-]{1,128}"
    return value if re.fullmatch(pattern, value, flags=re.ASCII) else None


def _catalogue_row(provider: str, source: dict[str, Any]) -> dict[str, Any]:
    reviewed = _REVIEWED.get(provider)
    return {
        "provider_id": provider,
        "inventory_sources": ["reviewed_documentation" if reviewed else "unresolved_route"],
        "native_protocol": reviewed[0] if reviewed else None,
        "supported_endpoints": reviewed[1][:] if reviewed else None,
        "native_auth": None, "model_endpoint_overrides": None, "cache_capability_ref": None,
        "integration_status": "documented_only" if reviewed else "unknown",
        "recommended_mode": "callback", "sources": [source],
        "limitations": ["Membership proves neither chat support nor cache compatibility.",
                        "Endpoint lists describe reviewed scopes, not all supported endpoints."],
    }


def _installed_inventory() -> tuple[dict[str, Any], list[dict[str, Any]]]:
    report: dict[str, Any] = {"available": False, "version": None, "limitations": []}
    try:
        distribution = metadata.distribution("litellm")
    except metadata.PackageNotFoundError:
        report["limitations"] = ["LiteLLM is not installed; installed provider inventory unavailable."]
        return report, []
    report.update(available=True, version=distribution.version)
    rows: list[dict[str, Any]] = []
    try:
        path = Path(str(distribution.locate_file("litellm/types/utils.py")))
        if path.stat().st_size > _LIMIT:
            raise ValueError("source_limit")
        raw = path.read_bytes()
        tree = ast.parse(raw)
        enum = next((node for node in tree.body
                     if isinstance(node, ast.ClassDef) and node.name == "LlmProviders"), None)
        if enum is None:
            raise ValueError("enum_unavailable")
        for node in enum.body:
            if not isinstance(node, (ast.Assign, ast.AnnAssign)):
                continue
            value = node.value
            provider = _identifier(value.value if isinstance(value, ast.Constant) else None)
            if provider is None:
                report["limitations"].append("dynamic_enum_members")
                continue
            source = _source(_ENUM_URL, "installed_enum_identifier_only",
                             version=distribution.version, sha256=digest(raw),
                             path="litellm/types/utils.py", line=node.lineno)
            row = _catalogue_row(provider, source)
            row["inventory_sources"] = ["installed_enum"]
            rows.append(row)
    except (OSError, ValueError, SyntaxError, RecursionError):
        report["limitations"].append("installed_enum_unavailable")
    try:
        path = Path(str(distribution.locate_file("litellm/llms/openai_like/providers.json")))
        if path.stat().st_size > _LIMIT:
            raise ValueError("source_limit")
        raw = path.read_bytes()
        registry = json.loads(raw)
        if not isinstance(registry, dict):
            raise ValueError("registry_schema_unknown")
        for key, value in registry.items():
            provider = _identifier(key)
            if provider is None or not isinstance(value, dict):
                report["limitations"].append("unknown_registry_entry")
                continue
            source = _source(_JSON_URL, "installed_registry_identifier_only",
                             version=distribution.version, sha256=digest(raw),
                             path="litellm/llms/openai_like/providers.json")
            row = _catalogue_row(provider, source)
            row["inventory_sources"] = ["installed_openai_like_registry"]
            rows.append(row)
    except (OSError, ValueError, RecursionError):
        report["limitations"].append("installed_openai_like_registry_unavailable")
    report["limitations"] = sorted(set(report["limitations"]))
    report["provider_count"] = len({row["provider_id"] for row in rows})
    return report, rows


def _configuration(path: str, line: int, kind: str, values: dict[str, object],
                   unresolved: list[str], protocol: str | None = None,
                   native_provider: str | None = None) -> dict[str, Any]:
    model = _identifier(values.get("model"), model=True)
    custom = _identifier(values.get("custom_llm_provider"))
    has_base = any(key in values for key in ("api_base", "base_url", "baseURL"))
    provider = custom or (model.split("/", 1)[0] if model and "/" in model else None)
    if native_provider:
        provider = None if has_base else native_provider
    if has_base:
        unresolved.append("endpoint_override")
    if model is None:
        unresolved.append("model")
    if "custom_llm_provider" in values and custom is None:
        unresolved.append("custom_llm_provider")
    if provider not in _REVIEWED:
        unresolved.append("provider")
    return {
        "path": path, "line": line, "kind": kind, "provider": provider, "model": model,
        "model_alias": _identifier(values.get("model_name"), model=True),
        "protocol": protocol, "api_base_present": has_base,
        "status": "unresolved" if unresolved else "source_observed",
        "unresolved": sorted(set(unresolved)),
    }


class _PythonInventory(ast.NodeVisitor):
    def __init__(self, path: str) -> None:
        self.path = path
        self.aliases: dict[str, str] = {}
        self.rows: list[dict[str, Any]] = []
        self.depth = 0
        self.conditional_depth = 0

    def visit_Import(self, node: ast.Import) -> None:
        for alias in node.names:
            self.aliases[alias.asname or alias.name.split(".")[0]] = alias.name

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if not node.level and node.module:
            for alias in node.names:
                self.aliases[alias.asname or alias.name] = f"{node.module}.{alias.name}"

    def _name(self, node: ast.expr) -> str:
        if isinstance(node, ast.Name):
            return self.aliases.get(node.id, "")
        if isinstance(node, ast.Attribute):
            base = self._name(node.value)
            return f"{base}.{node.attr}" if base else ""
        return ""

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        old_aliases = self.aliases.copy()
        old_aliases.pop(node.name, None)
        self.aliases.pop(node.name, None)
        self.depth += 1
        for argument in [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]:
            self.aliases.pop(argument.arg, None)
        for variadic_argument in (node.args.vararg, node.args.kwarg):
            if variadic_argument is not None:
                self.aliases.pop(variadic_argument.arg, None)
        for statement in node.body:
            self.visit(statement)
        self.depth -= 1
        self.aliases = old_aliases

    visit_AsyncFunctionDef = visit_FunctionDef

    def _unbind(self, node: ast.AST) -> None:
        if isinstance(node, ast.Name):
            self.aliases.pop(node.id, None)
        elif isinstance(node, (ast.Tuple, ast.List)):
            for child in node.elts:
                self._unbind(child)

    def _branches(self, branches: list[list[ast.stmt]]) -> None:
        initial = self.aliases.copy()
        results = []
        self.conditional_depth += 1
        for branch in branches:
            self.aliases = initial.copy()
            for statement in branch:
                self.visit(statement)
            results.append(self.aliases)
        self.conditional_depth -= 1
        self.aliases = {name: value for name, value in initial.items()
                        if all(branch.get(name) == value for branch in results)}

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        self._branches([node.body, node.orelse])

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        self.visit(node.iter)
        self._unbind(node.target)
        self._branches([node.body, node.orelse, []])

    visit_AsyncFor = visit_For

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self.visit(node.value)
        self._unbind(node.target)

    def visit_Assign(self, node: ast.Assign) -> None:
        if any(self._name(target) == "litellm.custom_provider_map" for target in node.targets):
            if isinstance(node.value, (ast.List, ast.Tuple)):
                for item in node.value.elts:
                    values = self._dictionary(item)
                    self.rows.append(_configuration(
                        self.path, item.lineno, "custom_provider_registry",
                        {"custom_llm_provider": values.get("provider")}, ["custom_handler"],
                    ))
        self.visit(node.value)
        for target in node.targets:
            self._unbind(target)

    @staticmethod
    def _dictionary(node: ast.AST) -> dict[str, object]:
        if not isinstance(node, ast.Dict):
            return {}
        return {key.value: value.value if isinstance(value, ast.Constant) else None
                for key, value in zip(node.keys, node.values, strict=True)
                if isinstance(key, ast.Constant) and isinstance(key.value, str)}

    def _router(self, node: ast.Call, unresolved: list[str]) -> bool:
        model_list = next((kw.value for kw in node.keywords if kw.arg == "model_list"), None)
        if not isinstance(model_list, (ast.List, ast.Tuple)) or not model_list.elts:
            return False
        for item in model_list.elts:
            values = self._dictionary(item)
            params = next((value for key, value in zip(item.keys, item.values, strict=True)
                           if isinstance(key, ast.Constant) and key.value == "litellm_params"), None
                          ) if isinstance(item, ast.Dict) else None
            values.update(self._dictionary(params) if params is not None else {})
            self.rows.append(_configuration(self.path, item.lineno, "litellm_router", values,
                                            unresolved[:]))
        return True

    def visit_Call(self, node: ast.Call) -> None:
        name = self._name(node.func)
        litellm_call = name in {f"litellm.{method}" for method in _METHODS}
        native = _NATIVE.get(name)
        if litellm_call or native:
            values: dict[str, object] = {
                kw.arg: kw.value.value if isinstance(kw.value, ast.Constant) else None
                for kw in node.keywords if kw.arg is not None
            }
            unresolved = ["kwargs_unpacking"] if any(kw.arg is None for kw in node.keywords) else []
            if self.depth:
                unresolved.append("wrapper_forwarding")
            if self.conditional_depth:
                unresolved.append("conditional_flow")
            if node.args:
                unresolved.append("positional_arguments")
            if name != "litellm.Router" or not self._router(node, unresolved):
                self.rows.append(_configuration(
                    self.path, node.lineno, "native_client" if native else "litellm_call", values,
                    unresolved, native[1] if native else None, native[0] if native else None,
                ))
        self.generic_visit(node)


def _yaml_scalar(text: str) -> str | None:
    value = text.strip()
    if value.startswith(('"', "'")) and len(value) > 1 and value[-1] == value[0]:
        value = value[1:-1]
    else:
        value = value.split(" #", 1)[0].strip()
    return _identifier(value, model=True)


def _yaml_inventory(text: str, path: str) -> list[dict[str, Any]]:
    # shortcut: inspect block-style model_list only; use a reviewed YAML parser for richer syntax.
    rows: list[dict[str, Any]] = []
    values: dict[str, object] = {}
    start = 0
    list_indent: int | None = None
    params_indent: int | None = None
    child_indent: int | None = None
    entry_indent: int | None = None
    unresolved: list[str] = []
    for line_number, line in enumerate(text.splitlines(), 1):
        stripped = line.lstrip(" ")
        if not stripped or stripped.startswith("#"):
            continue
        indent = len(line) - len(stripped)
        if indent == 0 and re.fullmatch(r"model_list:\s*(?:#.*)?", stripped):
            list_indent = indent
            continue
        if list_indent is None:
            continue
        if indent <= list_indent and not stripped.startswith("-"):
            break
        if re.match(r"-\s+model_name:", stripped) and (
            entry_indent is None or indent == entry_indent
        ):
            if start:
                rows.append(_configuration(path, start, "litellm_yaml", values, unresolved))
            values, unresolved = {}, []
            start, params_indent, child_indent = line_number, None, None
            entry_indent = indent
            values["model_name"] = _yaml_scalar(stripped.split(":", 1)[1])
        elif (start and entry_indent is not None and indent == entry_indent + 2
              and re.fullmatch(r"litellm_params:\s*(?:#.*)?", stripped)):
            params_indent = indent
            child_indent = None
        elif start and params_indent is not None and indent > params_indent:
            if child_indent is None:
                child_indent = indent
            if indent != child_indent:
                continue
            match = re.match(r"(model|custom_llm_provider|api_base|base_url):\s*(.*)$", stripped)
            if match:
                key, value = match.groups()
                if key in values:
                    unresolved.append("duplicate_key")
                    values[key] = None
                else:
                    values[key] = _yaml_scalar(value)
        elif params_indent is not None and indent <= params_indent:
            params_indent = None
    if start:
        rows.append(_configuration(path, start, "litellm_yaml", values, unresolved))
    return rows


def detect_configuration(root: Path) -> dict[str, Any]:
    """Inspect bounded Python and simple LiteLLM YAML without writes/imports/env reads."""
    root = Path(root).absolute()
    if not root.is_dir() or root.is_symlink() or bool(getattr(root, "is_junction", lambda: False)()):
        raise ValueError("Routing detection requires an existing, non-linked directory.")
    files: list[dict[str, str]] = []
    configurations: list[dict[str, Any]] = []
    for directory, directories, names in os.walk(root, followlinks=False):
        directories[:] = sorted(name for name in directories
                                if name not in _EXCLUDED and not name.startswith(".")
                                and not (Path(directory) / name).is_symlink()
                                and not bool(getattr(Path(directory) / name, "is_junction",
                                                     lambda: False)()))
        for name in sorted(names):
            if Path(name).suffix not in {".py", ".yaml", ".yml"} or name.startswith("."):
                continue
            relative = (Path(directory) / name).relative_to(root).as_posix()
            status = "inspected"
            try:
                path = safe_path(root, relative)
                if path.stat().st_size > _LIMIT:
                    status = "source_limit"
                else:
                    raw = path.read_bytes()
                    if path.suffix == ".py":
                        encoding, _ = tokenize.detect_encoding(io.BytesIO(raw).readline)
                        tree = ast.parse(raw.decode(encoding))
                        if sum(1 for _ in ast.walk(tree)) > 50_000:
                            raise ValueError("source_limit")
                        visitor = _PythonInventory(relative)
                        visitor.visit(tree)
                        configurations.extend(visitor.rows)
                    else:
                        configurations.extend(_yaml_inventory(raw.decode("utf-8-sig"), relative))
            except (SyntaxError, UnicodeError, LookupError, RecursionError):
                status = "parse_error"
            except (OSError, ValueError):
                status = "read_error"
            files.append({"path": relative, "status": status})
    installed, installed_rows = _installed_inventory()
    catalogue = {provider: _catalogue_row(provider, _source(data[2], "reviewed_endpoint_subset"))
                 for provider, data in _REVIEWED.items()}
    for row in installed_rows:
        provider = row["provider_id"]
        if provider in catalogue:
            catalogue[provider]["sources"].extend(row["sources"])
            catalogue[provider]["inventory_sources"].extend(row["inventory_sources"])
        else:
            catalogue[provider] = row
    for row in configurations:
        provider = row["provider"]
        if provider is not None and provider not in catalogue:
            catalogue[provider] = _catalogue_row(provider, {
                "path": row["path"], "line": row["line"], "scope": "target_literal_only",
                "live_tested": False,
            })
    return {
        "schema_version": 1, "root": str(root), "created_at": utc_now(), "files": files,
        "configurations": configurations,
        "provider_catalogue": [catalogue[provider] for provider in sorted(catalogue)],
        "installed_litellm": installed,
        "limitations": [
            "Static literals do not prove final provider, model, endpoint, or wrapper forwarding.",
            "No target code imported, environment values resolved, or target configuration changed.",
            "YAML inventory supports simple block model_list deployments only; other syntax is unresolved.",
            "Catalogue is reviewed documentation plus installed enum/registry/custom IDs; it is not "
            "every-provider support, and config classes can add undiscovered routes.",
            "Native protocol translation belongs to the configured LiteLLM deployment.",
        ],
    }


def integration_guide(provider: str, mode: str = "callback") -> dict[str, Any]:
    """Return scoped, documentation-only instructions; never rewrite a configuration."""
    if mode not in {"callback", "proxy", "messages"}:
        raise ValueError("Integration mode must be callback, proxy, or messages.")
    reviewed = _REVIEWED.get(provider)
    guide: dict[str, Any] = {
        "schema_version": 1, "provider": _identifier(provider), "mode": mode,
        "status": "documented_only" if reviewed else "unknown",
        "scope": "existing_litellm_python_runtime", "native_protocol": reviewed[0] if reviewed else None,
        "client_protocol": None, "configuration_paths": [], "template": None, "steps": [],
        "sources": [_source(_DOCS + "observability/custom_callback", "SDK_sync_async_callbacks")],
        "limitations": ["Documentation-backed instructions; installed-version/live compatibility untested.",
                        "Client product names do not establish transport override paths.",
                        "Unknown provider/model/endpoint capabilities remain unknown."],
    }
    if not reviewed:
        guide["steps"] = ["Identify the actual SDK/protocol and existing LiteLLM deployment manually."]
        return guide
    guide["sources"].append(_source(reviewed[2], "reviewed_native_protocol_subset"))
    if mode == "callback":
        guide["template"] = (
            "import litellm\nfrom cacheopt.integrations.litellm import create_callback\n\n"
            "# observer is an existing cacheopt.observer.Observer instance.\n"
            "litellm.callbacks.append(create_callback(observer))\n"
        )
        guide["steps"] = ["Append once inside the existing LiteLLM Python runtime before calls.",
                          "Keep provider configuration and existing callbacks intact.",
                          "Flush/close the observer before process exit; verify each final route."]
        guide["limitations"].append(
            "SDK callback hooks differ from proxy-only hooks; no-log and special batch paths may be excluded."
        )
    else:
        guide["sources"].extend([
            _source(_DOCS + "proxy/user_keys", "client_to_proxy_base_url_and_proxy_key"),
            _source(_DOCS + "proxy/configs", "existing_proxy_deployment_keys"),
        ])
        guide["scope"] = "client_to_existing_litellm_proxy"
        guide["client_protocol"] = "openai_compatible"
        guide["steps"] = [
            "Retain the existing LiteLLM startup command and verified deployment/model alias.",
            "Use the proxy credential for the client; keep provider credentials upstream.",
            "Inspect final provider/model/endpoint and native cache usage before claiming compatibility.",
        ]
        if mode == "proxy":
            guide["configuration_paths"] = ["model_list[].model_name",
                                            "model_list[].litellm_params.model",
                                            "general_settings.master_key"]
            guide["template"] = (
                "import os\nfrom openai import OpenAI\n\n"
                "# Example local proxy address: use your existing verified deployment address.\n"
                "client = OpenAI(base_url='http://127.0.0.1:4000/v1',\n"
                "                api_key=os.environ['LITELLM_API_KEY'])\n"
                "# Send the already-configured model alias, not an inferred provider model.\n"
            )
        else:
            guide["scope"] = "messages_client_to_existing_litellm_proxy"
            guide["client_protocol"] = "anthropic_messages"
            guide["sources"].append(_source(_DOCS + "providers/openai_compatible",
                                             "messages_bridge_requires_endpoint_compatibility"))
            guide["limitations"].append(
                "Messages to an openai/ deployment can require Responses support; do not globally "
                "enable use_chat_completions_url_for_anthropic_messages without review."
            )
    return guide


def verify_observation(observation: object, *, provider: str | None = None,
                       model: str | None = None, protocol: str | None = None,
                       endpoint: str | None = None) -> dict[str, Any]:
    """Check caller-supplied final-boundary evidence, without making a network probe.

    Expected fields are resolved_provider, resolved_model, protocol, endpoint,
    routing_verified=True, observation_level=attempt|batch_line, and normalized
    usage with observed counters and per-counter native-presence provenance.
    Attestation is evidence supplied by the caller, not independently authenticated.
    """
    record = observation if isinstance(observation, dict) else {}
    usage = record.get("usage")
    origins = [record.get(key) for key in ("capture_surface", "provenance", "origin", "evidence_kind")]
    if isinstance(usage, dict):
        origins.append(usage.get("provenance"))
    synthetic = any(isinstance(value, str) and re.search(
        r"(?:^|[^a-z])(synthetic|simulation|simulated|fixture|mock)(?:$|[^a-z])", value.lower()
    ) for value in origins)
    checks: dict[str, dict[str, str]] = {}
    for name, key, expected in [("provider", "resolved_provider", provider),
                                ("model", "resolved_model", model),
                                ("protocol", "protocol", protocol),
                                ("endpoint", "endpoint", endpoint)]:
        value = _identifier(record.get(key), model=name == "model")
        if name == "protocol" and value not in _PROTOCOLS:
            value = None
        if name == "endpoint" and value not in _ENDPOINTS:
            value = None
        status = "inconclusive" if value in (None, "unknown") else "verified"
        if status == "verified" and expected is not None and value != expected:
            status = "failed"
        checks[name] = {"status": status}
    checks["routing"] = {"status": "verified" if record.get("routing_verified") is True
                         and record.get("observation_level") in ("attempt", "batch_line")
                         and not synthetic
                         else "inconclusive"}
    counters: dict[str, int] = {}
    if isinstance(usage, dict) and not synthetic:
        states, provenance = usage.get("states"), usage.get("counter_provenance")
        if isinstance(states, dict) and isinstance(provenance, dict):
            for field in ("cache_read_tokens", "cache_write_tokens"):
                value, source = usage.get(field), provenance.get(field)
                if (type(value) is int and 0 <= value <= (1 << 53) - 1
                        and states.get(field) == "observed" and isinstance(source, dict)
                        and source.get("native_presence") in ("mapping", "sdk_fields_set")
                        and isinstance(source.get("source_path"), str) and source["source_path"]):
                    counters[field] = value
    checks["native_cache_usage"] = {"status": "verified" if counters else "inconclusive"}
    statuses = {check["status"] for check in checks.values()}
    status = "failed" if "failed" in statuses else (
        "inconclusive" if "inconclusive" in statuses else "verified")
    return {"schema_version": 1, "status": status, "checks": checks,
            "cache_hit": counters["cache_read_tokens"] > 0
            if "cache_read_tokens" in counters else None,
            "limitations": ["Caller-supplied final-boundary evidence is not independent authentication.",
                            "Verification does not prove marker delivery, cache savings, or answer quality."]}
