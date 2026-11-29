"""Apply the benchmark candidate with a formatting-preserving CST edit."""
from __future__ import annotations

import argparse
from pathlib import Path

import libcst as cst


class ExistingFactory(cst.CSTTransformer):
    def __init__(self) -> None:
        self.functions: list[str] = []

    def visit_FunctionDef(self, node: cst.FunctionDef) -> bool:
        self.functions.append(node.name.value)
        return True

    def leave_FunctionDef(self, original_node: cst.FunctionDef, updated_node: cst.FunctionDef) -> cst.FunctionDef:
        self.functions.pop()
        return updated_node

    def leave_If(self, original_node: cst.If, updated_node: cst.If) -> cst.If | cst.RemovalSentinel:
        if not self.functions or self.functions[-1] != "_set_cache_control":
            return updated_node
        expression = cst.Module([]).code_for_node(original_node.test)
        if expression == 'entry["content"] is None':
            return updated_node.with_changes(
                test=cst.parse_expression('entry["content"] is None or entry["role"] == "tool"'),
                leading_lines=[cst.EmptyLine(comment=cst.Comment(
                    "# Preserve tool-result content representation while marking the message."))],
            )
        if expression == 'entry["role"] == "tool"':
            return cst.RemoveFromParent()
        return updated_node

    def leave_ImportFrom(self, original_node: cst.ImportFrom, updated_node: cst.ImportFrom) -> cst.ImportFrom:
        if cst.Module([]).code_for_node(original_node.module) == "minisweagent.models.litellm_model":
            return updated_node.with_changes(module=cst.parse_expression("minisweagent.models"),
                                             names=[cst.ImportAlias(cst.Name("get_model"))])
        return updated_node

    def leave_Call(self, original_node: cst.Call, updated_node: cst.Call) -> cst.Call:
        if isinstance(original_node.func, cst.Name) and original_node.func.value == "LitellmModel":
            assert len(original_node.args) == 1
            assert original_node.args[0].keyword.value == "model_name"
            return updated_node.with_changes(func=cst.Name("get_model"),
                                             args=[cst.Arg(original_node.args[0].value)])
        return updated_node

    def leave_SimpleString(self, original_node: cst.SimpleString, updated_node: cst.SimpleString) -> cst.SimpleString:
        if original_node.evaluated_value == "minisweagent.run.hello_world.LitellmModel":
            return cst.SimpleString('"minisweagent.run.hello_world.get_model"')
        return updated_node


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repo", type=Path)
    args = parser.parse_args()
    for relative in ("src/minisweagent/run/hello_world.py", "tests/run/test_run_hello_world.py",
                     "src/minisweagent/models/utils/cache_control.py"):
        path = args.repo / relative
        original = path.read_text(encoding="utf-8")
        candidate = cst.parse_module(original).visit(ExistingFactory()).code
        if candidate != original:
            path.write_text(candidate, encoding="utf-8", newline="")


if __name__ == "__main__":
    main()
