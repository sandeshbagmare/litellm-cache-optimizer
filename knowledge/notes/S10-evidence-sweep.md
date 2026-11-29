# S10 Evidence completeness sweep

Owner: `/root/sweep_sources`. Claimed and completed: **2026-11-29**. State: in review. No product code. Lead owns shared coordination edits.

## Scope and verdict

Read AGENTS.md, STATUS.md, TASKS.md, the knowledge index and LEADS.md. Mechanically inspected all completed R-series notes present in this checkout for retrieval date, source-link and confidence metadata. Read R16/R17/R18a/R19/R20/R21/R26/R27 and relevant source-accounting passages more deeply. This is not a claim that link presence proves a claim, nor a claim every note was independently fact-checked. In-progress S-series placeholders are excluded from evidence assessment.

One **material implementation-contract gap** was found: SDK object serialization can erase the absent-versus-null distinction which R16 correctly requires. The specific SDK presence API and required adapter tests were not recorded in the reviewed notes. This finding means this sweep itself is not a no-new-findings saturation result. It is resolved at the design level by the explicit policy below; implementation still needs tests.

## S10-01: retain field-presence evidence at SDK boundaries

### Primary evidence, retrieved 2026-11-29

**E1, high confidence for documented OpenAI Python behavior:** [Official OpenAI Python README, ?How to tell whether None means null or missing?](https://github.com/openai/openai-python#how-to-tell-whether-none-means-null-or-missing), current rendered lines 898?906, explains that absent and JSON-null fields both appear as Python None. Its documented discriminator is `.model_fields_set`. This is an SDK behavior claim, not a provider billing rule.

**E2, high confidence for inspected current source:** [OpenAI completion_usage.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/types/completion_usage.py), `PromptTokensDetails`, lines 33?48, declares cached_tokens and cache_write_tokens as Optional[int] with None defaults. Therefore checking those attributes alone cannot tell whether a usage subfield was supplied. The moving `main` link establishes the observed source only; test installed SDK versions before claiming runtime compatibility.

**E3, high confidence for inspected current source:** [OpenAI _models.py](https://raw.githubusercontent.com/openai/openai-python/main/src/openai/_models.py), `BaseModel.to_dict`, `model_dump`, and the Pydantic-v1 model_fields_set compatibility property. `to_dict` defaults exclude_unset to True; `model_dump` defaults it to False. Both expose controls for excluding null/default values. This difference matters: arbitrary conversion helpers need not retain the same presence semantics.

**E4, high confidence for Pydantic's documented API:** [Pydantic BaseModel API](https://pydantic.dev/docs/validation/latest/api/pydantic/base_model/), `model_fields_set`, `model_dump`, `model_construct`, says fields-set records explicitly set instance fields, while exclude_unset and exclude_none are separate serialization policies. Thus a generic dump with defaults can introduce null fields; excluding nulls can remove explicit null evidence. Instance presence is not a cryptographic or transport-level attestation of original wire presence, especially after reconstruction/mutation. The latter is a design inference from the construction and copying contracts, not a tested provider behavior.

### Gap and consequence

R16 distinguishes absent, explicit null and observed integer zero, and requests SDK-object tests. It does not specify how to retain that distinction before turning an SDK object into a mapping. A callback implementation that uses getattr(field, None), plain model_dump, or excludes every None can irreversibly collapse states before the normalizer receives them. Mapping-level tests alone would miss this bug. Do not promote an SDK default into observed usage or say an absent cache counter was explicitly null.

### Proposed contract (project policy)

1. Make observation_surface explicit: raw_wire_json, provider_sdk_object, LiteLLM_normalized_object, or unknown. These are labels, not inferred from provider name.
2. In an adapter for a known installed SDK, obtain allowlisted usage fields with instance field-presence metadata, preserving explicit null and integer zero. Prefer a tested presence-preserving conversion or per-field presence access. Do not generically serialize request/response objects or execute arbitrary serializers from unknown objects.
3. Preserve nested field presence as well as the top-level usage object. Parent present does not prove its cache detail fields were present.
4. If an intermediate wrapper already erased presence, label presence_unknown. Continue using independently known numeric counters where valid, but do not manufacture wire provenance. Missing/null remain unavailable for cache metrics according to R16.
5. A raw usage payload retained for diagnostics must keep its surface/provenance label. An SDK dump is not described as raw provider wire usage. Privacy rules in R22 still apply; this recommendation does not authorize broad content retention.
6. Field-presence handling is part of each adapter's sourced contract and plugin/runtime re-verification checklist, not a one-time implementation assumption.

### Required tests

- For both usage-details and nested SDK objects, distinguish `{}`, `{"cached_tokens": null}`, and `{"cached_tokens": 0}` after adapter conversion.
- Prove a default dump round-trip cannot silently change absent into observed-null, and exclude_none cannot silently change explicit-null into absent.
- Preserve an explicit zero when another alias contains a positive value; report the alias conflict using R16's authority rule.
- A reconstructed object without trustworthy presence metadata yields presence_unknown, not observed wire presence.
- Compare dict, provider-SDK and LiteLLM-normalized forms without changing the documented input-total basis.
- A failing SDK serializer or unfamiliar object remains a telemetry error/unavailable record and cannot interrupt the model call.

## Local experiment

A throwaway installed-Pydantic BaseModel with an optional cached_tokens field was instantiated from the three payloads above. Observed: absent and null both have None value, fields-set differs, default dumps collapse those first two states, and exclude_unset preserves them. Integer zero remains explicit. Results are recorded in `research/S10-sdk-presence-experiment.json`.

This experiment is **not** an OpenAI SDK test or provider capture. It supports the serialization failure mechanism only. The installed SDK adapter must still be tested separately; no token/cost/latency improvement is claimed.

## Other audit outcomes

- The reviewed notes correctly distinguish research examples and synthetic vectors from real captures, and preserve major unresolved provider mismatches. No factual certification is inferred from that structural observation.
- Latest provider inventory, unsupported routes, immutable source pins, field mappings, live-provider recordings, exact transport tests, transitive evidence coverage, and fresh host installation are already explicit leads in R21/R26/R27 and other notes; they are not duplicated as new discoveries here.
- Shared index/task status lagged newer notes at the time read. This is coordination drift for the lead to fix, not evidence that those tasks failed or that their claims are false.

## Lead handoff

Add S10-01 to usage-adapter acceptance tests and to the evidence registry under SDK serialization/provenance. Link this note and the local experiment. Mark S10 in review; source dates and confidence are per item above. No shared file edits, commits, product code, credentials, model requests or remote writes by this agent.
