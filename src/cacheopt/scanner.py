"""Bounded, read-only source inventory. Source reconstruction is never a wire capture."""

from __future__ import annotations

import ast
import io
import json
import os
import re
import tokenize
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

from cacheopt.common import digest, utc_now

_LIMIT = 2_000_000
_UNKNOWN = object()
_EXCLUDED = {
    "venv",
    "env",
    "build",
    "dist",
    "node_modules",
    "__pycache__",
    "site-packages",
    "htmlcov",
    "coverage",
    "vendor",
    "artifacts",
}
_PROVIDERS = {
    "openai",
    "anthropic",
    "azure",
    "bedrock",
    "vertex_ai",
    "gemini",
    "deepseek",
    "xai",
    "mistral",
    "fireworks_ai",
    "together_ai",
    "openrouter",
    "groq",
    "ollama",
}
_METHODS = {"completion", "acompletion", "responses", "aresponses", "embedding", "aembedding"}
_RULES: dict[str, tuple[str, str, str, list[str]]] = {
    "dynamic_timestamp": (
        "Timestamp in request content",
        "A clock expression can change a reused prefix.",
        "Review its position and compare captured prefixes before changing it.",
        ["OPENAI_PREFIX"],
    ),
    "dynamic_random": (
        "Random value in request",
        "A random or unique value is present in a request expression.",
        "Check whether this value must occur before the intended reuse boundary.",
        ["OPENAI_PREFIX"],
    ),
    "history_mutation": (
        "History requires runtime comparison",
        "History, slicing or mutation prevents proof of an append-only prefix.",
        "Capture paired request prefixes and retain the declared comparison boundary.",
        ["APPEND_ONLY_CONTEXT"],
    ),
    "reordered_tools": (
        "Tool order can change",
        "A tool expression is sorted, reversed, shuffled or otherwise mutated.",
        "Review ordered tool definitions; do not reorder tools automatically.",
        ["TOOL_STABILITY"],
    ),
    "unstable_json": (
        "Review JSON serialization order",
        "A reachable JSON serializer does not explicitly enable sorted object keys; this is not proof of runtime instability.",
        "Approve deterministic string-key serialization only with existing semantic guards; arrays and content must retain their order.",
        ["REGRESSION_BOUNDARY", "AST_BYTE_COORDINATES"],
    ),
    "unstable_cache_key": (
        "Cache key is dynamic or unresolved",
        "The source cannot establish a stable cache routing key.",
        "Check the actual provider/model key contract; never rotate or remove a key automatically.",
        ["OPENAI_KEY_SCOPE", "XAI_KEYS", "MISTRAL_KEY"],
    ),
    "missing_cache_markers": (
        "Explicit caching needs boundary review",
        "Explicit mode is requested but no source-resolved marker or injection configuration was found.",
        "Verify model and endpoint support and inspect the final request before configuring markers.",
        ["OPENAI_MODES", "LITELLM_INJECTION"],
    ),
    "ttl_order": (
        "Review explicit TTL ordering",
        "Source-resolved Anthropic-style markers put a longer TTL after a shorter one.",
        "Check the final provider request and supported model before changing boundary TTLs.",
        ["ANTHROPIC_TTL_ORDER"],
    ),
    "ttl_value": (
        "Unrecognized explicit marker TTL",
        "A literal marker TTL is outside the scoped Anthropic marker values.",
        "Check the model, API dialect and existing configuration; no TTL change is automatic.",
        ["ANTHROPIC_MARKERS"],
    ),
    "wrapper_forwarding": (
        "Wrapper forwarding is unverified",
        "A local wrapper calls LiteLLM; accepting kwargs alone does not prove forwarding.",
        "Inspect the application-owned final boundary and use existing deployment configuration first.",
        ["LITELLM_INJECTION", "CALL_ARGUMENT_ORDER"],
    ),
    "unresolved_request": (
        "Request cannot be fully reconstructed",
        "Only literal and local expressions were inspected; runtime values or paths remain unknown.",
        "Use opt-in observation to verify the final request without storing content.",
        ["AST_BYTE_COORDINATES", "TELEMETRY_EXCLUSIONS"],
    ),
    "parse_error": (
        "Source could not be parsed",
        "The source has an unsupported encoding, syntax or resource shape.",
        "Resolve this analysis gap before relying on the inventory.",
        ["AST_BYTE_COORDINATES"],
    ),
    "source_limit": (
        "Source exceeds the analysis limit",
        "The source exceeds the bounded static-analysis size or node budget.",
        "Review this file separately; no request reconstruction was attempted.",
        ["AST_BYTE_COORDINATES"],
    ),
    "read_error": (
        "Source could not be read",
        "The source was unavailable to the read-only inventory.",
        "Check local file access and repeat the audit.",
        ["AST_BYTE_COORDINATES"],
    ),
}


def _identity(value: object) -> str:
    return digest(
        json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode()
    )[:24]


@dataclass
class _Value:
    scalar: Any = _UNKNOWN
    items: tuple[_Value, ...] | None = None
    fields: dict[str, _Value] | None = None
    tags: frozenset[str] = frozenset()
    serializers: tuple[tuple[ast.Call, bool], ...] = ()
    line: int = 0
    column: int = 0


def _combine(values: list[_Value], **kwargs: Any) -> _Value:
    serializers = tuple(item for v in values for item in v.serializers)[:1000]
    return _Value(
        tags=frozenset().union(*(v.tags for v in values)),
        serializers=serializers,
        **kwargs,
    )


def _plain(value: _Value, budget: list[int] | None = None) -> Any:
    budget = [10_000] if budget is None else budget
    budget[0] -= 1
    if value.tags or budget[0] < 0:
        return _UNKNOWN
    if value.items is not None:
        result = [_plain(item, budget) for item in value.items]
        return _UNKNOWN if any(item is _UNKNOWN for item in result) else result
    if value.fields is not None:
        mapping = {key: _plain(item, budget) for key, item in value.fields.items()}
        return _UNKNOWN if any(item is _UNKNOWN for item in mapping.values()) else mapping
    return value.scalar


def _field(value: _Value, key: str) -> _Value:
    return (value.fields or {}).get(key, _Value(tags=frozenset({"unresolved"})))


def _segment(value: _Value) -> dict[str, Any]:
    dynamic = value.tags & {"timestamp", "random", "history", "reordered"}
    return {
        "stability": "dynamic"
        if dynamic
        else "unresolved"
        if "unresolved" in value.tags
        else "stable",
        "categories": sorted(value.tags) or ["literal"],
        "line": value.line,
        "column": value.column,
    }


def _messages(value: _Value) -> dict[str, Any]:
    order: list[dict[str, Any]] = []
    for index, item in enumerate(value.items or ()):
        role = _plain(_field(item, "role"))
        content = _field(item, "content")
        segments = list(content.items) if content.items is not None else [content]
        order.append(
            {
                "index": index,
                "role": role
                if role in ("system", "developer", "user", "assistant", "tool", "function")
                else "unknown",
                "segments": [_segment(part) for part in segments],
            }
        )
    return {
        "state": "unresolved"
        if "unresolved" in value.tags
        else "symbolic"
        if value.tags
        else "literal",
        "order": order,
        "unresolved": sorted(value.tags & {"unresolved", "history"}),
    }


def _model(value: Any, provider: Any = None) -> tuple[str, str | None]:
    explicit = provider if isinstance(provider, str) and provider in _PROVIDERS else "unknown"
    if not isinstance(value, str):
        return explicit, None
    prefix = value.split("/", 1)[0]
    if prefix in _PROVIDERS:
        explicit = prefix
    safe = bool(re.fullmatch(r"[A-Za-z0-9_.:/-]{1,160}", value))
    safe = safe and not re.search(r"(?i)(secret|private|canary|password|token|sk-)", value)
    return explicit, value if safe and explicit != "unknown" else None


def _markers(value: _Value, budget: list[int] | None = None) -> list[tuple[str, Any]]:
    budget = [10_000] if budget is None else budget
    budget[0] -= 1
    if budget[0] < 0:
        return []
    found: list[tuple[str, Any]] = []
    for key, child in (value.fields or {}).items():
        if key in {"cache_control", "cachePoint", "prompt_cache_breakpoint"}:
            found.append((key, _plain(_field(child, "ttl"))))
        else:
            found.extend(_markers(child, budget))
    for child in value.items or ():
        found.extend(_markers(child, budget))
    return found


def _contains(value: _Value, target: _Value, seen: set[int] | None = None) -> bool:
    if value is target:
        return True
    seen = set() if seen is None else seen
    if id(value) in seen or len(seen) > 10_000:
        return False
    seen.add(id(value))
    return any(
        _contains(child, target, seen)
        for child in [*(value.items or ()), *(value.fields or {}).values()]
    )


@dataclass
class _Report:
    files: list[dict[str, Any]] = field(default_factory=list)
    calls: list[dict[str, Any]] = field(default_factory=list)
    findings: list[dict[str, Any]] = field(default_factory=list)

    def finding(
        self,
        rule: str,
        path: str,
        sha: str | None,
        line: int = 1,
        column: int = 0,
        proposal: dict[str, Any] | None = None,
    ) -> None:
        identity = "finding-" + _identity([path, rule, line, column, sha])
        if any(item["id"] == identity for item in self.findings):
            return
        title, rationale, suggestion, evidence = _RULES[rule]
        self.findings.append(
            {
                "id": identity,
                "rule_id": rule,
                "path": path,
                "line": line,
                "column": column,
                "title": title,
                "rationale": rationale,
                "risk": "review",
                "evidence": evidence,
                "suggestion": suggestion,
                "proposal": proposal,
                "file_sha256": sha,
            }
        )


class _Analyzer(ast.NodeVisitor):
    def __init__(
        self, report: _Report, path: str, sha: str, shadowed: set[str] | None = None
    ) -> None:
        self.report, self.path, self.sha = report, path, sha
        self.aliases: dict[str, str] = {}
        self.values: dict[str, _Value] = {}
        self.routes: dict[str, dict[str, _Value]] = {}
        self.wrappers: dict[str, dict[str, Any]] = {}
        self.stack: list[ast.AST] = []
        self.tainted_modules: set[str] = set(shadowed or ())
        self.dynamic_bindings = False

    def visit(self, node: ast.AST) -> Any:
        self.stack.append(node)
        result = super().visit(node)
        self.stack.pop()
        return result

    def qualified(self, node: ast.AST) -> str:
        if isinstance(node, ast.Name):
            alias = self.aliases.get(node.id, "")
            return "" if alias.split(".")[0] in self.tainted_modules else alias
        if isinstance(node, ast.Attribute):
            parent = self.qualified(node.value)
            return parent + "." + node.attr if parent else ""
        return ""

    def value(self, node: ast.AST | None, depth: int = 0) -> _Value:
        if node is None or depth > 35:
            return _Value(tags=frozenset({"unresolved"}))
        position: dict[str, Any] = {
            "line": getattr(node, "lineno", 0),
            "column": getattr(node, "col_offset", 0),
        }
        if isinstance(node, ast.Constant):
            return _Value(scalar=node.value, **position)
        if isinstance(node, ast.Name):
            return self.values.get(
                node.id,
                _Value(
                    tags=frozenset(
                        {"unresolved", "history"}
                        if "history" in node.id.lower()
                        else {"unresolved"}
                    ),
                    **position,
                ),
            )
        if isinstance(node, (ast.List, ast.Tuple, ast.Set)):
            children = [self.value(item, depth + 1) for item in node.elts]
            result = _combine(children, items=tuple(children), **position)
            if isinstance(node, ast.Set):
                result.tags |= {"unresolved", "reordered"}
            return result
        if isinstance(node, ast.Dict):
            children = [self.value(item, depth + 1) for item in node.values]
            keys = [self.value(key, depth + 1) for key in node.keys]
            fields = {
                _plain(key): value
                for key, value in zip(keys, children, strict=True)
                if isinstance(_plain(key), str)
            }
            result = _combine(children + keys, fields=fields, **position)
            if len(fields) != len(keys):
                result.tags |= {"unresolved"}
            return result
        if isinstance(node, ast.BinOp) and isinstance(node.op, ast.Add):
            left, right = self.value(node.left, depth + 1), self.value(node.right, depth + 1)
            if left.items is not None or right.items is not None:
                if len(left.items or ()) + len(right.items or ()) > 10_000:
                    return _Value(tags=frozenset({"unresolved"}), **position)
                return _combine(
                    [left, right], items=(left.items or ()) + (right.items or ()), **position
                )
            result = _combine([left, right], **position)
            a, b = _plain(left), _plain(right)
            if isinstance(a, str) and isinstance(b, str):
                result.scalar = a + b
            else:
                result.tags |= {"unresolved"}
            return result
        children = [
            self.value(child, depth + 1)
            for child in ast.iter_child_nodes(node)
            if isinstance(child, ast.expr)
        ]
        result = _combine(children, **position)
        if isinstance(node, ast.Call):
            name = self.qualified(node.func)
            args = [self.value(arg, depth + 1) for arg in node.args]
            keywords = [self.value(kw.value, depth + 1) for kw in node.keywords]
            result = _combine(args + keywords, **position)
            if name == "json.dumps":
                options = {kw.arg: self.value(kw.value, depth + 1) for kw in node.keywords}
                if _plain(options.get("sort_keys", _Value())) is not True:
                    standard_options = {
                        "skipkeys",
                        "ensure_ascii",
                        "check_circular",
                        "allow_nan",
                        "indent",
                        "separators",
                    }
                    eligible = bool(
                        args
                        and args[0].fields is not None
                        and _plain(args[0]) is not _UNKNOWN
                        and all(
                            kw.arg in standard_options
                            and _plain(self.value(kw.value, depth + 1)) is not _UNKNOWN
                            for kw in node.keywords
                        )
                        and len(args) == 1
                    )
                    result.tags |= {"json_unsorted"}
                    result.serializers += ((node, eligible),)
                return result
            if name in {
                "time.time",
                "time.time_ns",
                "datetime.datetime.now",
                "datetime.datetime.utcnow",
                "datetime.datetime.today",
                "datetime.date.today",
            }:
                result.tags |= {"timestamp"}
            elif name.startswith(("random.", "uuid.", "secrets.")):
                result.tags |= {"random"}
            else:
                result.tags |= {"unresolved"}
            if isinstance(node.func, ast.Name) and node.func.id in {"sorted", "reversed"}:
                result.tags |= {"reordered"}
        elif isinstance(node, ast.Subscript):
            result.tags |= {"history", "unresolved"}
        elif isinstance(node, (ast.JoinedStr, ast.FormattedValue)):
            if not children:
                result.tags |= {"unresolved"}
        else:
            result.tags |= {"unresolved"}
        return result

    def visit_Import(self, node: ast.Import) -> None:
        for item in node.names:
            self.aliases[item.asname or item.name.split(".")[0]] = (
                item.name if item.asname else item.name.split(".")[0]
            )

    def visit_ImportFrom(self, node: ast.ImportFrom) -> None:
        if node.level:
            return
        for item in node.names:
            if item.name == "*":
                self.dynamic_bindings = True
            self.aliases[item.asname or item.name] = (node.module or "") + "." + item.name

    def visit_Global(self, node: ast.Global | ast.Nonlocal) -> None:
        self.dynamic_bindings = True

    visit_Nonlocal = visit_Global

    def visit_Match(self, node: ast.Match) -> None:
        self.dynamic_bindings = True
        self.generic_visit(node)

    def bind(self, target: ast.AST, value: _Value, alias: str = "") -> None:
        if isinstance(target, ast.Name):
            self.aliases.pop(target.id, None)
            self.values[target.id] = value
            if alias:
                self.aliases[target.id] = alias
        elif isinstance(target, (ast.List, ast.Tuple)):
            for child in target.elts:
                self.bind(child, _Value(tags=frozenset({"unresolved"})))
        else:
            self.mutate(target)

    def mutate(self, target: ast.AST, reordered: bool = False, opaque: bool = False) -> None:
        attribute_mutation = isinstance(target, (ast.Attribute, ast.Subscript))
        while isinstance(target, (ast.Attribute, ast.Subscript)):
            target = target.value
        if isinstance(target, ast.Name):
            qualified = self.aliases.get(target.id, "")
            if (attribute_mutation or opaque) and qualified:
                self.tainted_modules.add(qualified.split(".")[0])
            old = self.values.get(target.id, _Value())
            affected = [
                name
                for name, value in self.values.items()
                if _contains(value, old) or _contains(old, value)
            ]
            for name in set(affected) | {target.id}:
                self.values[name] = _Value(
                    tags=old.tags
                    | {"unresolved", "history"}
                    | ({"reordered"} if reordered else set()),
                    line=getattr(target, "lineno", 0),
                    column=getattr(target, "col_offset", 0),
                )
                self.aliases.pop(name, None)

    def visit_Assign(self, node: ast.Assign) -> None:
        self.visit(node.value)
        value, alias = self.value(node.value), self.qualified(node.value)
        if isinstance(node.value, ast.Call) and self.qualified(node.value.func) == "litellm.Router":
            alias = "litellm.Router.instance"
            deployments = next(
                (self.value(k.value) for k in node.value.keywords if k.arg == "model_list"),
                _Value(),
            )
            for target in node.targets:
                if isinstance(target, ast.Name):
                    self.routes[target.id] = {}
                    for row in deployments.items or ():
                        name = _plain(_field(row, "model_name"))
                        if isinstance(name, str):
                            self.routes[target.id][name] = _field(row, "litellm_params")
        for target in node.targets:
            self.bind(target, value, alias)

    def visit_AnnAssign(self, node: ast.AnnAssign) -> None:
        if node.value is not None:
            self.visit(node.value)
        self.bind(
            node.target, self.value(node.value), self.qualified(node.value) if node.value else ""
        )

    def visit_AugAssign(self, node: ast.AugAssign) -> None:
        self.visit(node.value)
        self.mutate(node.target)

    def visit_NamedExpr(self, node: ast.NamedExpr) -> None:
        self.visit(node.value)
        self.bind(node.target, self.value(node.value), self.qualified(node.value))

    def visit_Delete(self, node: ast.Delete) -> None:
        for target in node.targets:
            self.mutate(target)

    def visit_FunctionDef(self, node: ast.FunctionDef | ast.AsyncFunctionDef) -> None:
        for expression in [
            *node.decorator_list,
            *node.args.defaults,
            *(value for value in node.args.kw_defaults if value is not None),
        ]:
            self.visit(expression)
        outer_aliases, outer_values = self.aliases, self.values
        self.aliases = dict(outer_aliases)
        self.values = {name: _Value(tags=frozenset({"unresolved"})) for name in outer_values}
        parameters = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        parameters += [p for p in (node.args.vararg, node.args.kwarg) if p is not None]
        local_names = {p.arg for p in parameters}
        pending: list[ast.AST] = list(node.body)
        while pending:
            child = pending.pop()
            if isinstance(child, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                local_names.add(child.name)
                continue
            if isinstance(child, ast.Name) and isinstance(child.ctx, (ast.Store, ast.Del)):
                local_names.add(child.id)
            if isinstance(child, (ast.Import, ast.ImportFrom)):
                local_names.update(a.asname or a.name.split(".")[0] for a in child.names)
            pending.extend(ast.iter_child_nodes(child))
        for name in local_names | {node.name}:
            self.aliases.pop(name, None)
            self.values[name] = _Value(tags=frozenset({"unresolved"}))
        before = len(self.report.calls)
        for statement in node.body:
            self.visit(statement)
        enclosed = self.report.calls[before:]
        self.aliases, self.values = outer_aliases, outer_values
        self.aliases.pop(node.name, None)
        self.values.pop(node.name, None)
        if enclosed:
            name = f"wrapper:{node.name}:{node.lineno}"
            kwargs = node.args.kwarg.arg if node.args.kwarg else None
            locations = {(c["line"], c["column"]) for c in enclosed}
            forwards = bool(
                kwargs
                and any(
                    k.arg is None and isinstance(k.value, ast.Name) and k.value.id == kwargs
                    for call in ast.walk(node)
                    if isinstance(call, ast.Call) and (call.lineno, call.col_offset) in locations
                    for k in call.keywords
                )
            )
            self.wrappers[name] = {
                "line": node.lineno,
                "accepts_kwargs": kwargs is not None,
                "forwards_kwargs": forwards,
                "state": "source_hint_only",
            }
            self.aliases[node.name] = name

    visit_AsyncFunctionDef = visit_FunctionDef

    def visit_Lambda(self, node: ast.Lambda) -> None:
        for expression in [
            *node.args.defaults,
            *(value for value in node.args.kw_defaults if value is not None),
        ]:
            self.visit(expression)
        aliases, values = self.aliases, self.values
        self.aliases, self.values = (
            dict(aliases),
            {name: _Value(tags=frozenset({"unresolved"})) for name in values},
        )
        parameters = [*node.args.posonlyargs, *node.args.args, *node.args.kwonlyargs]
        parameters += [item for item in (node.args.vararg, node.args.kwarg) if item is not None]
        for parameter in parameters:
            self.aliases.pop(parameter.arg, None)
        self.visit(node.body)
        self.aliases, self.values = aliases, values

    def visit_ListComp(
        self, node: ast.ListComp | ast.SetComp | ast.GeneratorExp | ast.DictComp
    ) -> None:
        aliases, values = self.aliases, self.values
        self.aliases, self.values = dict(aliases), dict(values)
        for generator in node.generators:
            self.visit(generator.iter)
            self.bind(generator.target, _Value(tags=frozenset({"unresolved"})))
            for condition in generator.ifs:
                self.visit(condition)
        if isinstance(node, ast.DictComp):
            self.visit(node.key)
            self.visit(node.value)
        else:
            self.visit(node.elt)
        self.aliases, self.values = aliases, values

    visit_SetComp = visit_ListComp
    visit_GeneratorExp = visit_ListComp
    visit_DictComp = visit_ListComp

    def visit_ClassDef(self, node: ast.ClassDef) -> None:
        for expression in [
            *node.decorator_list,
            *node.bases,
            *(keyword.value for keyword in node.keywords),
        ]:
            self.visit(expression)
        self.aliases.pop(node.name, None)
        self.values.pop(node.name, None)
        aliases, values = dict(self.aliases), dict(self.values)
        for statement in node.body:
            self.visit(statement)
        self.aliases, self.values = aliases, values

    def visit_If(self, node: ast.If) -> None:
        self.visit(node.test)
        self.alternatives([node.body, node.orelse])

    def alternatives(self, branches: list[list[ast.stmt]]) -> None:
        before_a, before_v = dict(self.aliases), dict(self.values)
        changed: set[str] = set()
        for statements in branches:
            self.aliases, self.values = dict(before_a), dict(before_v)
            for statement in statements:
                self.visit(statement)
            changed |= {
                name
                for name in self.aliases.keys() | before_a.keys()
                if self.aliases.get(name) != before_a.get(name)
            }
            changed |= {
                name
                for name in self.values.keys() | before_v.keys()
                if self.values.get(name) is not before_v.get(name)
            }
        self.aliases, self.values = before_a, before_v
        for name in changed:
            self.aliases.pop(name, None)
            self.values[name] = _Value(tags=frozenset({"unresolved"}))

    def visit_For(self, node: ast.For | ast.AsyncFor) -> None:
        self.visit(node.iter)
        self.bind(node.target, _Value(tags=frozenset({"unresolved"})))
        self.alternatives([node.body, node.orelse])

    visit_AsyncFor = visit_For

    def visit_While(self, node: ast.While) -> None:
        self.visit(node.test)
        self.alternatives([node.body, node.orelse])

    def visit_Try(self, node: ast.Try | ast.TryStar) -> None:
        self.alternatives([node.body + node.orelse, *(handler.body for handler in node.handlers)])
        for statement in node.finalbody:
            self.visit(statement)

    visit_TryStar = visit_Try

    def visit_With(self, node: ast.With | ast.AsyncWith) -> None:
        for item in node.items:
            self.visit(item.context_expr)
            if item.optional_vars:
                self.bind(item.optional_vars, _Value(tags=frozenset({"unresolved"})))
        for statement in node.body:
            self.visit(statement)

    visit_AsyncWith = visit_With

    def visit_Call(self, node: ast.Call) -> None:
        self.generic_visit(node)
        name = self.qualified(node.func)
        direct = name in {
            prefix + method
            for prefix in ("litellm.", "litellm.Router.instance.")
            for method in _METHODS
        }
        wrapper = self.wrappers.get(name)
        if direct or wrapper:
            self.record(node, name, wrapper)
        if isinstance(node.func, ast.Attribute) and node.func.attr in {
            "append",
            "extend",
            "insert",
            "pop",
            "remove",
            "clear",
            "update",
            "setdefault",
            "sort",
            "reverse",
            "__setitem__",
        }:
            self.mutate(node.func.value, node.func.attr in {"sort", "reverse"})
        if name in {"random.shuffle", "random.sample"} and node.args:
            self.mutate(node.args[0], True)
        if isinstance(node.func, ast.Name) and node.func.id in {
            "exec",
            "eval",
            "globals",
            "locals",
            "__import__",
        }:
            self.dynamic_bindings = True
        if not direct and not wrapper and name not in {"json.dumps", "litellm.Router"}:
            for argument in [*node.args, *(kw.value for kw in node.keywords)]:
                self.escape(argument)

    def escape(self, expression: ast.AST) -> None:
        if isinstance(expression, (ast.Name, ast.Attribute, ast.Subscript)):
            self.mutate(expression, opaque=True)
        elif not isinstance(
            expression,
            (ast.Call, ast.Lambda, ast.ListComp, ast.SetComp, ast.DictComp, ast.GeneratorExp),
        ):
            for child in ast.iter_child_nodes(expression):
                self.escape(child)

    def record(self, node: ast.Call, name: str, wrapper: dict[str, Any] | None) -> None:
        kwargs = {kw.arg: self.value(kw.value) for kw in node.keywords if kw.arg is not None}
        model = _plain(kwargs.get("model", _Value()))
        route: _Value | None = None
        if (
            isinstance(node.func, ast.Attribute)
            and isinstance(node.func.value, ast.Name)
            and isinstance(model, str)
        ):
            route = self.routes.get(node.func.value.id, {}).get(model)
        provider, model_hint = _model(
            _plain(_field(route, "model")) if route else model,
            _plain(kwargs.get("custom_llm_provider", _Value())),
        )
        prompt = [
            kwargs[key]
            for key in ("tools", "system", "instructions", "messages", "input")
            if key in kwargs
        ]
        content = _combine(prompt)
        messages = kwargs.get(
            "messages", kwargs.get("input", _Value(tags=frozenset({"unresolved"})))
        )
        tools = kwargs.get("tools", _Value(items=()))
        unresolved = sorted(content.tags & {"unresolved", "history"})
        if any(kw.arg is None for kw in node.keywords) or node.args:
            unresolved.append("expanded_or_positional_arguments")
        if wrapper:
            unresolved.append("wrapper_runtime_forwarding")
        if self.dynamic_bindings:
            unresolved.append("dynamic_bindings")
        flow = {
            "awaited": any(isinstance(parent, ast.Await) for parent in self.stack),
            "loop": any(
                isinstance(
                    parent,
                    (
                        ast.For,
                        ast.AsyncFor,
                        ast.While,
                        ast.comprehension,
                        ast.ListComp,
                        ast.SetComp,
                        ast.DictComp,
                        ast.GeneratorExp,
                    ),
                )
                for parent in self.stack
            ),
            "exception_branch": any(
                isinstance(parent, (ast.Try, ast.TryStar, ast.ExceptHandler))
                for parent in self.stack
            ),
            "conditional": any(
                isinstance(parent, (ast.If, ast.IfExp, ast.Match)) for parent in self.stack
            ),
            "stream": _plain(kwargs.get("stream", _Value())) is True,
            "fallback_configured": any(
                key in kwargs for key in ("fallbacks", "context_window_fallbacks", "num_retries")
            ),
        }
        call = {
            "id": "call-" + _identity([self.path, node.lineno, node.col_offset, self.sha]),
            "path": self.path,
            "line": node.lineno,
            "column": node.col_offset,
            "file_sha256": self.sha,
            "kind": "wrapper" if wrapper else "router" if "Router.instance" in name else "sdk",
            "async": name.rsplit(".", 1)[-1].startswith("a") or flow["awaited"],
            "provider": provider,
            "model": model_hint,
            "endpoint": "responses"
            if "responses" in name
            else "embeddings"
            if "embedding" in name
            else "chat",
            "boundary": "static_source_only",
            "messages": _messages(messages),
            "tools": {
                "state": "unresolved" if "unresolved" in tools.tags else "literal",
                "ordering": "reordered"
                if "reordered" in tools.tags
                else "unresolved"
                if tools.tags
                else "literal",
                "order": [
                    {"index": i, **_segment(tool)} for i, tool in enumerate(tools.items or ())
                ],
            },
            "flow": flow,
            "wrapper": wrapper,
            "unresolved": unresolved,
        }
        self.report.calls.append(call)
        for tag, rule in (
            ("timestamp", "dynamic_timestamp"),
            ("random", "dynamic_random"),
            ("history", "history_mutation"),
        ):
            if tag in content.tags:
                self.report.finding(rule, self.path, self.sha, node.lineno, node.col_offset)
        if "reordered" in tools.tags:
            self.report.finding(
                "reordered_tools", self.path, self.sha, node.lineno, node.col_offset
            )
        key = kwargs.get("prompt_cache_key")
        if key and (_plain(key) is _UNKNOWN or key.tags):
            self.report.finding(
                "unstable_cache_key", self.path, self.sha, node.lineno, node.col_offset
            )
            if "random" in key.tags:
                self.report.finding(
                    "dynamic_random", self.path, self.sha, node.lineno, node.col_offset
                )
        for serializer, eligible in content.serializers:
            proposal = None
            in_test = _test_file(self.path)
            if (
                eligible
                and not wrapper
                and not in_test
                and not unresolved
                and not flow["conditional"]
                and not flow["loop"]
                and not flow["exception_branch"]
            ):
                proposal = {
                    "operation": "json_sort_keys",
                    "line": serializer.lineno,
                    "column": serializer.col_offset,
                }
            self.report.finding(
                "unstable_json",
                self.path,
                self.sha,
                serializer.lineno,
                serializer.col_offset,
                proposal,
            )
        all_values = _Value(fields=kwargs)
        markers = _markers(all_values)
        injection = kwargs.get("cache_control_injection_points") or (
            route and _field(route, "cache_control_injection_points")
        )
        mode = _plain(_field(kwargs.get("prompt_cache_options", _Value()), "mode"))
        if (
            provider in {"openai", "azure"}
            and mode == "explicit"
            and not markers
            and not injection
            and not unresolved
        ):
            self.report.finding(
                "missing_cache_markers", self.path, self.sha, node.lineno, node.col_offset
            )
        if provider == "anthropic":
            ordered_markers = [
                marker
                for value in prompt
                for marker in _markers(value)
                if marker[0] == "cache_control"
            ]
            ttls = [ttl for _, ttl in ordered_markers]
            if any(ttl not in ("5m", "1h", _UNKNOWN) for ttl in ttls):
                self.report.finding("ttl_value", self.path, self.sha, node.lineno, node.col_offset)
            if any(ttl == "1h" and "5m" in ttls[:i] for i, ttl in enumerate(ttls)):
                self.report.finding("ttl_order", self.path, self.sha, node.lineno, node.col_offset)
        if wrapper:
            self.report.finding(
                "wrapper_forwarding", self.path, self.sha, node.lineno, node.col_offset
            )
        if unresolved:
            self.report.finding(
                "unresolved_request", self.path, self.sha, node.lineno, node.col_offset
            )


def _test_file(path: str) -> bool:
    name = Path(path).name
    return name.startswith("test_") or name.endswith("_test.py") or "tests" in Path(path).parts


def _linked(path: Path) -> bool:
    return path.is_symlink() or bool(getattr(path, "is_junction", lambda: False)())


def _paths(root: Path) -> list[Path]:
    paths: set[Path] = set()
    for current, directories, files in os.walk(root, followlinks=False):
        base = Path(current)
        directories[:] = sorted(
            d
            for d in directories
            if not d.startswith(".") and d.lower() not in _EXCLUDED and not _linked(base / d)
        )
        for name in files:
            path = base / name
            if _linked(path):
                continue
            if (
                not name.startswith(".")
                and (
                    name.endswith(".py")
                    or name
                    in {
                        "pyproject.toml",
                        "pytest.ini",
                        "setup.cfg",
                        "tox.ini",
                        "requirements.txt",
                        "requirements-dev.txt",
                        "Jenkinsfile",
                        "azure-pipelines.yml",
                    }
                )
            ) or name in {".coveragerc", ".gitlab-ci.yml"}:
                paths.add(path)
    workflows = root / ".github" / "workflows"
    if not _linked(root / ".github") and workflows.is_dir() and not _linked(workflows):
        paths.update(
            p
            for p in workflows.iterdir()
            if p.is_file() and p.suffix in {".yml", ".yaml"} and not _linked(p)
        )
    return sorted(paths, key=lambda path: path.relative_to(root).as_posix())


def _conventions(contents: dict[str, str]) -> dict[str, Any]:
    frameworks: set[str] = set()
    evidence: list[dict[str, str]] = []
    coverage_files: list[str] = []
    thresholds: set[float] = set()
    test_files = [path for path in contents if path.endswith(".py") and _test_file(path)]
    ci = [
        path
        for path in contents
        if path.startswith(".github/workflows/")
        or Path(path).name in {".gitlab-ci.yml", "Jenkinsfile", "azure-pipelines.yml"}
    ]
    for path, text in contents.items():
        if path.endswith(".py"):
            try:
                tree = ast.parse(text)
            except (SyntaxError, ValueError, RecursionError):
                continue
            imports = {
                a.name.split(".")[0]
                for n in ast.walk(tree)
                if isinstance(n, ast.Import)
                for a in n.names
            }
            imports |= {
                n.module.split(".")[0]
                for n in ast.walk(tree)
                if isinstance(n, ast.ImportFrom) and n.module
            }
            for framework in imports & {"pytest", "unittest"}:
                frameworks.add(framework)
                evidence.append({"path": path, "framework": framework, "kind": "import"})
        else:
            if "pytest" in text and (
                "pytest.ini" in path
                or "[tool.pytest" in text
                or "[tool:pytest]" in text
                or "[pytest]" in text
                or path in ci
                or "requirements" in path
            ):
                frameworks.add("pytest")
                evidence.append({"path": path, "framework": "pytest", "kind": "configuration"})
            if "coverage" in text or "--cov" in text or Path(path).name == ".coveragerc":
                coverage_files.append(path)
                thresholds.update(
                    float(value)
                    for value in re.findall(
                        r"(?:fail_under\s*=\s*|--cov-fail-under[=\s]+)(\d+(?:\.\d+)?)", text
                    )
                )
    return {
        "frameworks": sorted(frameworks),
        "framework_evidence": evidence,
        "test_files": sorted(test_files),
        "ci": sorted(ci),
        "coverage": {
            "configuration_files": sorted(coverage_files),
            "thresholds": sorted(thresholds),
            "measured_percent": None,
            "state": "configuration_only" if coverage_files else "unavailable",
        },
        "policy": "observed_only; no target tests or CI executed or changed",
    }


def proposals_for_source(path: str, data: bytes) -> list[dict[str, Any]]:
    """Rederive narrow operation descriptors in memory, including rollback validation."""
    target = Path(path)
    if target.is_absolute() or ".." in target.parts or not path:
        raise ValueError("Source label must be a relative path without traversal.")
    if len(data) > _LIMIT or target.suffix != ".py":
        return []
    report = _Report()
    try:
        encoding = tokenize.detect_encoding(io.BytesIO(data).readline)[0]
        tree = ast.parse(data.decode(encoding))
        if sum(1 for _ in ast.walk(tree)) > 100_000:
            return []
        _Analyzer(report, target.as_posix(), digest(data)).visit(tree)
    except (SyntaxError, UnicodeError, ValueError, LookupError, RecursionError, MemoryError):
        return []
    return [finding["proposal"] for finding in report.findings if finding["proposal"]]


def audit(root: Path) -> dict[str, Any]:
    """Inspect local source/configuration without importing, executing or writing target files."""
    root = root.absolute()
    if not root.is_dir() or any(_linked(part) for part in (root, *root.parents)):
        raise ValueError("Audit root must be an existing directory without linked ancestors.")
    report = _Report()
    contents: dict[str, str] = {}
    paths = _paths(root)
    shadowed = {
        path.parent.name if path.name == "__init__.py" else path.stem
        for path in paths
        if path.suffix == ".py"
        and (
            path.stem in {"json", "litellm"}
            or path.name == "__init__.py"
            and path.parent.name in {"json", "litellm"}
        )
    }
    for path in paths:
        relative = path.relative_to(root).as_posix()
        row: dict[str, Any] = {
            "path": relative,
            "sha256": None,
            "status": "inventoried",
            "language": "python" if path.suffix == ".py" else "configuration",
        }
        report.files.append(row)
        try:
            if path.stat().st_size > _LIMIT:
                row["status"] = "source_limit"
                report.finding("source_limit", relative, None)
                continue
            with path.open("rb") as stream:
                raw = stream.read(_LIMIT + 1)
            if len(raw) > _LIMIT:
                row["status"] = "source_limit"
                report.finding("source_limit", relative, None)
                continue
            sha = row["sha256"] = digest(raw)
            encoding = (
                tokenize.detect_encoding(io.BytesIO(raw).readline)[0]
                if path.suffix == ".py"
                else "utf-8-sig"
            )
            text = raw.decode(encoding)
            contents[relative] = text
            if path.suffix == ".py":
                tree = ast.parse(text)
                if sum(1 for _ in ast.walk(tree)) > 100_000:
                    row["status"] = "source_limit"
                    report.finding("source_limit", relative, sha)
                    continue
                row["status"] = "parsed"
                _Analyzer(report, relative, sha, shadowed).visit(tree)
            elif path.name == "pyproject.toml":
                tomllib.loads(text)
        except OSError:
            row["status"] = "read_error"
            report.finding("read_error", relative, row["sha256"])
        except (SyntaxError, UnicodeError, ValueError, LookupError, RecursionError, MemoryError):
            row["status"] = "parse_error"
            report.finding("parse_error", relative, row["sha256"])
    report.calls.sort(key=lambda call: (call["path"], call["line"], call["column"]))
    report.findings.sort(
        key=lambda finding: (
            finding["path"],
            finding["line"],
            finding["column"],
            finding["rule_id"],
        )
    )
    identity = {
        "schema_version": 1,
        "files": [{key: row[key] for key in ("path", "sha256", "status")} for row in report.files],
        "findings": [finding["id"] for finding in report.findings],
    }
    return {
        "schema_version": 1,
        "audit_id": "audit-" + _identity(identity),
        "root": "<audited-root>",
        "created_at": utc_now(),
        "files": report.files,
        "call_sites": report.calls,
        "findings": report.findings,
        "test_conventions": _conventions(contents),
        "limitations": [
            "Read-only static source evidence; target modules, tests and configuration are never executed or imported.",
            "Only literal/local expressions and proven import bindings are reconstructed; branches, wrappers, cross-file values and runtime mutation remain unresolved.",
            "Local json/litellm modules suppress imported-module assumptions; arbitrary runtime import paths and cross-file monkeypatching are not resolved.",
            "No prompt content, credentials, endpoint URLs, source excerpts or absolute paths are emitted; relative paths are retained for review and accepted edits.",
            "Source scanning excludes hidden directories, environments, links and build outputs; CI metadata under .github/workflows is inventoried separately.",
            "Each file is bounded to 2,000,000 bytes and 100,000 AST nodes; unsupported sources remain explicit gaps.",
            "Model names are hints from explicit provider prefixes or Router configuration; no model eligibility, token minimum, cache hit, cost or quality is inferred.",
            "Existing test/CI/coverage configuration is inventory only; measured coverage and final provider request forwarding are unavailable.",
        ],
    }
