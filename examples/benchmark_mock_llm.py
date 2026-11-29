"""Stdlib-only mock task interpreter, or one-command deterministic benchmark.

python examples/benchmark_mock_llm.py --benchmark --output artifacts/benchmark.json
python examples/benchmark_mock_llm.py < request.json
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from cacheopt.benchmark import main, mock_completion  # noqa: E402

if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        sys.argv.remove("--benchmark")
        sys.exit(main(sys.argv[1:]))
    try:
        response = mock_completion(json.load(sys.stdin))
    except (KeyError, TypeError, ValueError) as error:
        print(json.dumps({"error": type(error).__name__, "origin": "simulation"}), file=sys.stderr)
        sys.exit(2)
    print(json.dumps(response, allow_nan=False))
