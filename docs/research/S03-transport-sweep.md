# S03 ? Fresh transport contract sweep

Owner: `/root/sweep_transport`. Claimed and completed: **2026-11-29**. State: research complete, in review. Read AGENTS, STATUS, TASKS, R06, R17, R21, R22 and R25 before inspection. No product code, provider call, upstream test, source checkout or benchmark was executed. The lead serializes coordination edits. Four-minute scoped sweep; current `main` is mutable and is not an installed-version promise.

## Result

**Material gaps found; this sweep does not establish saturation.** Existing streaming/error/gateway boundaries remain defensible. Add batch-line collection and callback-selection coverage to the build contract. A lifecycle integration lead is promising but is not sufficiently verified to replace the proposed deployment mode.

## Primary evidence and exact scope

All retrieved **2026-11-29**. Confidence describes the observed document/source, not successful runtime execution.

### ST01 ? Batch line capture is a distinct opt-in surface

Sources:
- https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py ? `CustomLogger.async_log_batch_line_items`, lines 216?217.
- https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0 ? Batches and files; PR #41691.

The class declares `async_log_batch_line_items(payload)` for parts of a finished batch, conditional on `batch_line_item_callbacks`. The release note documents opt-in per-line exports after managed-batch billing. **High** for declaration/release note; actual custom-collector registration and payload dispatch remain untested. A success event for batch creation or status polling is not established evidence of per-line inference usage.

**Design consequence:** model a batch submission/status event separately from each completed inference line. Do not charge or count the same line again when retrieved or exported in multiple parts. Mark unavailable/incomplete usage when line evidence is absent. Require explicit configuration plus real LiteLLM dispatch fixtures before calling batch observation supported. Source record #41691 deserves a narrow follow-up for exact payload schema, pagination/part identity and registration behavior.

### ST02 ? Callback selection prevents an unconditional all-traffic promise

Sources:
- https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/litellm_logging.py ? `Logging.should_run_callback`, lines 3564?3587.

The current selection path skips ordinary custom loggers for requests with `no-log: true`, except configured accounting classes/overrides; it also honors dynamic callback disabling. **High** source observation, release/version-dependent. This is distinct from an exporter dropping events after capture.

**Design consequence:** existing privacy/opt-out policy must be preserved. Do not silently override it to satisfy a slogan that every request is observed. Report callback mode's coverage boundary, and distinguish configured request exclusions, unknown unobserved traffic, queue drops and parser failures. Where allowed by the operator's policy, gateway request counts can supply an independent denominator; a callback cannot count calls for which it was never invoked. A probe should verify expected route and callback registration without claiming other excluded traffic is observable.

### ST03 ? Optional in-proxy lifecycle candidate, not yet a deployment contract

Source:
- https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/integrations/custom_logger.py ? `async_setup_proxy`, `async_close_proxy`, lines 105?114.

New class declarations describe returning an HTTP router behind LiteLLM key authentication and shutdown after logs drain. Their invocation site was not verified: the inspected `proxy_server.py` had no `async_setup_proxy` match. **High** declaration, **unverified** registration/lifecycle execution and release availability.

**Design consequence:** this could avoid a second HTTP listener and duplicate authentication, but remain a researched candidate until actual dispatcher, accepted routes, auth dependencies, collision checks, shutdown and installed-version integration tests are established. Do not generate configuration using the hook solely from its docstring.

### ST04 ? Existing request/attempt and streaming separation reconfirmed

Sources:
- https://docs.litellm.ai/docs/observability/custom_callback ? Common Hooks and Per-Attempt Deployment Hooks, lines 79?98.
- https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/litellm_core_utils/streaming_handler.py ? `handle_openai_chat_completion_chunk`, lines 970?1007; OpenAI branch around 1842?1873.

The docs explicitly distinguish logical-request hooks from per-deployment attempts. The source extracts usage independently of choice count, preserves tool chunks with absent text, and treats explicit abort/error finish states as failures. **High** source/document observation; no dispatch fixture ran.

**Design consequence:** no change to R17's final-response-only aggregation, partial-stream uncertainty, raw-byte forwarding and no automatic POST-retry requirements. Test usage-only and choices-bearing terminal shapes; do not coerce a tool-call chunk without content into an empty/error response, and never count each chunk as a separate inference.

### ST05 ? Fail-open capture has a startup boundary

Source:
- https://docs.litellm.ai/release_notes/v1.108.0/v1-108-0 ? Breaking Changes, line 134, PR #46378.

The release note says the proxy fails startup when a configured logging callback cannot load. **High** official release note; runtime not reproduced.

**Design consequence:** ?metrics never fail a model call? must describe the initialized collector's runtime fault boundary, not promise that invalid dependencies/configuration cannot prevent startup. Provide a startup self-check and actionable dependency error; keep runtime parser/sink exceptions isolated without hiding upstream failures.

## Concrete build verification tasks (not run)

1. Actual LiteLLM dispatch test for configured batch line callback; verify submission/status does not add line tokens and repeated part delivery is idempotent.
2. Ordinary callback, `no-log`, and dynamically disabled callback cases; assert privacy policy is preserved and coverage limitation disclosed.
3. Collector dependency/configuration self-check failure produces an actionable startup result; initialized collector sink failure leaves model results/errors untouched.
4. Streaming usage with zero choices, choices plus usage, tool calls with `content=None`, explicit abort, and upstream disconnect; compare output/exception behavior with uninstrumented calls.
5. If adopting ST03, find invocation/route-registration implementation, pin release, verify proxy key auth and startup/shutdown behavior before shipping it.

## Open leads and stop condition

- **S03-L01, high:** exact batch-line payload and callback configuration/dispatch, source PR #41691. This is material for batch acceptance; do not mark batch capture complete without a test.
- **S03-L02, high:** callback selection/opt-out coverage must be an explicit product limitation and test.
- **S03-L03, medium:** optional authenticated in-proxy router lifecycle remains a candidate, not a required feature; it can be deferred if a tested callback + existing proxy mode is used.

Scope stop condition met: independently challenged source contracts and reported all material deltas found in the allotted sweep. No claims of exhaustive/provider/live verification. The lead should record S03 as in review, append this note to the index and log, and queue L01/L02 before relevant support claims.
