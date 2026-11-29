"""Run four existing Aider config/builder tests without provider access."""
from __future__ import annotations

import io
import json
import os
import sys
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from benchmark_case import DEFAULT_REPO, PROJECT, local_only_network


def main() -> int:
    repo = DEFAULT_REPO.resolve(strict=True)
    artifact = PROJECT / "artifacts/public-repo-benchmarks/aider"
    workdir = artifact / "upstream-workdir"
    workdir.mkdir(parents=True, exist_ok=True)
    os.chdir(workdir)
    sys.path.insert(0, str(repo))
    safe_environment = {key: os.environ[key] for key in (
        "SYSTEMROOT", "WINDIR", "TEMP", "TMP", "PATH", "COMSPEC", "PATHEXT",
    ) if key in os.environ}
    safe_environment.update(AIDER_ANALYTICS="false", AIDER_CHECK_UPDATE="false",
                            LITELLM_LOCAL_MODEL_COST_MAP="True")
    log = io.StringIO()
    names = [
        "tests.basic.test_main.TestMain.test_sonnet_and_cache_options",
        "tests.basic.test_main.TestMain.test_sonnet_and_cache_prompts_options",
        "tests.basic.test_main.TestMain.test_4o_and_cache_options",
        "tests.basic.test_coder.TestCoder.test_system_prompt_prefix",
    ]
    with patch.dict(os.environ, safe_environment, clear=True), \
            patch.object(Path, "home", return_value=artifact / "home"), local_only_network(), \
            redirect_stdout(log), redirect_stderr(log):
        from aider.models import Model

        with patch.object(Model, "get_model_info", return_value={"max_input_tokens": 200000}), \
                patch.object(Model, "validate_environment", return_value={}), \
                patch.object(Model, "token_count", return_value=100):
            suite = unittest.defaultTestLoader.loadTestsFromNames(names)
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
    (artifact / "upstream-selected.log").write_text(log.getvalue(), encoding="utf-8")
    summary = {
        "tests_run": result.testsRun,
        "passed": result.testsRun - len(result.failures) - len(result.errors) - len(result.skipped),
        "failures": len(result.failures), "errors": len(result.errors),
        "skipped": len(result.skipped), "names": names,
        "scope": "Unmodified upstream tests; metadata/environment/token-count helpers mocked. No model call or full upstream suite.",
    }
    (artifact / "upstream-selected.json").write_text(json.dumps(summary, indent=2) + "\n",
                                                        encoding="utf-8")
    print(json.dumps(summary, indent=2))
    return 0 if result.wasSuccessful() else 1


if __name__ == "__main__":
    raise SystemExit(main())
