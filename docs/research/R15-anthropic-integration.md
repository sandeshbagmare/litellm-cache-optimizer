# R15: Anthropic integration lead closure

Owner: /root/anthropic. Claimed/completed 2026-11-29. State: complete source investigation with explicit runtime gaps. No product code or live provider calls. Cross-read R01, R06, R04 and R02. Source retrieval date for every URL: 2026-11-29.

## Primary sources

- I1 https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/transformation.py ? current AnthropicConfig and request/response normalization.
- I2 https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/llms/anthropic/chat/handler.py ? current direct transport and stream handling.
- I3 https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/types/llms/anthropic.py ? protocol types; a broad type does not establish every route's passthrough behavior.
- I4 https://raw.githubusercontent.com/BerriAI/litellm/main/litellm/anthropic_beta_gated_fields.py ? copy-on-write beta-field stripping with drop_params behavior.
- I5 https://platform.claude.com/docs/en/build-with-claude/prompt-caching ? upstream semantics from R01.
- I6 https://platform.claude.com/docs/en/build-with-claude/cache-diagnostics ? upstream diagnostics contract from R01.

All main-branch files are mutable and not release pins. Confidence below is high for observed code branches, medium for end-to-end operation in any installed release.

## Findings

### AI01: Top-level automatic cache control explicitly mapped

I1 `get_supported_openai_params` includes `cache_control`. `map_openai_params` has a branch accepting a dictionary and copying it into `optional_params["cache_control"]`; its comment states this is top-level automatic prompt caching. Request construction spreads those optional request parameters into the Anthropic body. This closes R01's source question for the direct chat transform; it does not prove the installed Router/proxy/wrapper leaves the parameter intact before it gets there. R06's supported injection feature is an alternative to implementing another marker algorithm.

### AI02: Integer zero differs from noninteger zero

I1 maps `max_tokens`/`max_completion_tokens` using the incoming integer unchanged, whereas a noninteger is rounded then clamped to at least one. Consequently, integer `0` survives this particular mapper; float `0.0` does not. `get_config` supplies a default only when the configured value is None. Do not claim that every upstream generic validation, Router, proxy or wrapper allows zero until transport tests prove it. I5's warmup restrictions still govern provider acceptance. The recommended example must use the integer literal `max_tokens=0` and a shared-prefix explicit marker.

### AI03: No current normalized diagnostics guarantee

Searching the complete fetched I1 and I2 files found no `diagnostics` handling. I1's `_build_provider_specific_fields` explicitly accumulates citations, thinking, context-management/input-transformations, web/server tools, container, compaction and stop-reason fields, but not diagnostics. `transform_parsed_response` stores content in the original-response hidden field and then builds the normalized response; this is not a generic preservation of the full raw provider response.

Conclusion: I6's provider diagnostic feature must not be advertised as automatically exposed through `litellm.completion` merely because the Anthropic SDK supports it. Missing diagnostics in these inspected branches is evidence of an integration gap, not proof that every other LiteLLM endpoint strips it. Native messages passthrough, raw-response access or a supported transport observer needs an actual version-pinned test.

### AI04: extra_body is a candidate input path, not a verified solution

I1's `admitted_extra_body` blocks routing keys plus messages/system/tools/stream and merges unguarded fields after validation. `diagnostics` is not in that local guarded set. It also prevents extra_body max_tokens from raising an admitted request cap unless dropping/capping is allowed. This makes a diagnostics extra_body field a plausible wire-input candidate, but its reachability through generic parameter extraction and response retention remain unproven. Do not ship a default adapter from this inference alone.

### AI05: Fallback policy may remove beta-dependent features

I4 explains that when a provider leg drops a beta header, associated body fields can be removed under drop_params. Helpers use copy-on-write so a fallback leg can retain original input. This strengthens R06's requirement to inspect each actual provider attempt and final wire body instead of checking a source-level kwargs dictionary.

## Cross-note reconciliation

- R01 accurately states the provider and official SDK support automatic caching, diagnostics and zero-output warmup. R15 narrows LiteLLM compatibility: automatic field is directly mapped, integer zero is locally preserved, normalized diagnostics remains unverified.
- R06's callback proposal should collect raw numeric usage safely; it must not assume every novel provider response extension survives normalization.
- R04 documents model/API-specific Bedrock behavior. Nothing in direct AnthropicConfig alone overrides those platform differences.
- R02's new OpenAI breakpoint dialect makes dialect identification essential. Do not apply Anthropic's `cache_control` to an unfamiliar OpenAI model as a generic fallback.

## Material gaps and next experiments

1. Pin a released LiteLLM version; intercept outgoing direct sync/async, Router and proxy requests. Assert top-level automatic marker and integer max_tokens zero survive. No provider cost is required for a transport-level test.
2. Supply synthetic Anthropic diagnostics in nonstreaming and message_start responses. Verify native messages versus completion normalization and document which supported API retains it.
3. Verify the generic extra_body path and guards in the pinned version before proposing a tiny adapter; no monkey patch.
4. Run authenticated repeated-prefix calls only after network/API access exists; record writes, reads, TTLs, actual model, duration and all attempts. Source compatibility is not a measured improvement.

The research is not saturated: the full end-to-end diagnostics path and release pin are material unresolved leads. Guessed experimental_pass_through transformation URLs returned 404 and are not evidence of absent functionality. The primary SDK-versus-LiteLLM distinction is sufficient to prevent a false documentation promise now.

Task update for lead: R15 done; output knowledge/notes/R15-anthropic-integration.md. Queue transport fixtures and native diagnostic preservation probe. No shared coordination changes or commits.
