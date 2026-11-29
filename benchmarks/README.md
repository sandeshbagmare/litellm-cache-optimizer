# Synthetic reference measurement

reference.json was executed after commit07794b1 with Python3.14.8 using:

```sh
python -S examples/benchmark_mock_llm.py --benchmark --output artifacts/benchmark-public.json
```

Twenty deterministic mock cases:95% eligible reuse,76% total-input hits,20/20 paired fixture checks,zero deterministic quality loss. The illustrative input-only rate arithmetic gives67.4% reduction; these are declared mock units/rates, not provider tokenization, model equivalence or actual prices. All three degraded controls are rejected. Real provider calls0; live cache/quality/cost/latency remain unavailable. Local overhead is measured local fixture execution only. The fixture records are synthetic, not captures.
