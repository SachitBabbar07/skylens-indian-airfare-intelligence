# SkyLens project QA and prediction validation

29 November 2026, India Standard Time

## A. Overall status

**PARTIAL PASS.** SkyLens runs locally, the Economy market search and research demonstration workflows passed, and all final automated tests passed. The project still lacks independent checkout-price evidence and an approved INR model. Both live Business searches reached the upstream timeout.

## B. Project components tested

| Component | Verification |
| --- | --- |
| Frontend | Production Vite build and Chromium at desktop and 390 px. Checked airport suggestions, exclusion of the selected opposite airport, swap, journey type, date bounds, party and class controls, loading, results, edit, no stale result, and network failure and recovery. |
| Backend and API | Real HTTP checks covered all 23 OpenAPI paths, both app pages, documentation, compiled assets, the CSV download, malformed bodies, invalid input, and allowed and disallowed CORS preflights. An additional 12 real concurrent health requests succeeded. |
| Research ML | Loaded both native CatBoost binaries. Verified preprocessing, metadata, native feature ordering and categorical indices, independent replay of saved holdouts, support gates, repeated native inference, and 13-term SHAP reconciliation. |
| Data preparation and integrity | Checked original and processed files against both frozen manifests. Verified exclusions, duplicate handling, temporal partitions and airport/profile joins using the preserved artifacts and existing regression tests. |
| Market and source selection | Live keyless Kiwi searches, genuine archived replay, malformed data and transport fault tests. The existing selector uses an approved model if available and otherwise considers a compatible market sample. There is no validated combined estimate. |
| Security and deployment | Ran the Windows launcher, production asset checks, dependency scans and installation dry runs, repository scans, and log/CORS tests. The app ran bound to loopback. Hosted deployment was outside this verification. |

Browser DevTools recorded one POST after the double-click. The request contained BOM, BLR, 8 December, Economy and two adults. The rendered route, date, party, source, median and range matched the real JSON response. Changing the date removed the prior result, and the retry recovered the actual search after a temporary block on the local estimate path. The viewport and request block were restored. Chromium reported no warnings or errors on the successful page and Research views, including after the final restart. Route filters, saved metrics, the research acknowledgement and SHAP displayed correctly. At 390 px the document width was 375 px, with no horizontal page overflow. The inspected Uvicorn log excerpt contained no unexpected errors or tracebacks.

## C. Prediction validation

### Genuine holdouts

| Model | Rows | MAE | RMSE | Median absolute error | R² | Mean bias (prediction − observed) | Within ±10% / ±20% / ±50% |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| Cabin 2023 | 88,773 | 2,339.76 | 4,376.35 | 998.19 | 0.9470 | +266.70 | 56.72% / 77.46% / 95.83% |
| Network 2020 | 5,445 | 2,764.66 | 4,664.68 | 1,583.13 | 0.4266 | −570.09 | 29.55% / 53.79% / 90.41% |

The 94,218 native outputs reproduced the archived holdout scores, with zero nonfinite or nonpositive outputs. Errors in the table use **unverified source units**. Cabin holdout inputs use 41–50 days of lead time. The research tool's eligible Cabin profiles use leads of 1–35 days. The Network model has no profile reaching the 50-observation support threshold. Both holdouts therefore had **zero rows in the current research serving domain**, and both online intervals remain withheld. Historical interval coverage on the respective offline holdouts was 89.24% and 85.16%.

The HTTP profile pass ran **1,776 prediction requests and 592 SHAP requests** over all 592 eligible Cabin profiles, plus 15 explicit negative prediction cases. An independent pass used 71 distinct genuine Cabin fitting observations across all 42 eligible routes, eight airlines, all three cabins and stops 0–2. It recorded **174 expected prediction successes, 67 expected rejections, and zero failures**, including identical serial and concurrent results and one-field comparisons. Those cases establish supported-domain execution and repeatability. Their outcomes were not used as a generalization metric.

### Group performance and data leakage

| Model and group | Rows | MAE |
| --- | ---: | ---: |
| Cabin AMD → MAA | 1,471 | 4,429.79 |
| Cabin HYD → MAA | 1,697 | 1,540.09 |
| Cabin BLR → DEL | 3,485 | 1,641.47 |
| Cabin Economy / Premium Economy / Business | 48,907 / 13,609 / 26,257 | 1,303.00 / 1,349.98 / 4,783.85 |
| Cabin Vistara / IndiGo | 44,889 / 13,107 | 3,070.97 / 1,299.54 |
| Cabin ≤120 min / 481–1,440 min | 4,293 / 50,391 | 677.62 / 2,666.03 |
| Network BOM → DEL / DEL → GOI | 54 / 33 | 1,238.85 / 3,602.29 |
| Network arrivals into SXR | 146 | 8,357.09 |
| Network lead 0–7 / 8–14 / 15–28 days | 1,540 / 1,259 / 2,646 | 4,462.19 / 2,286.17 / 2,004.36 |
| Network ≤120 min / >1,440 min | 218 / 1,086 | 1,091.38 / 3,360.48 |
| Network unseen routes / routes with 1–9 fit records | 37 / 1,498 | 2,582.14 / 3,115.64 |

All 903 subgroup rows are in the local evidence file `data/cache/qa-20261129/research_model_holdout_groups.csv`, covering 42 Cabin and 645 Network directional routes plus endpoint, airline, cabin, lead and duration slices. The unseen Network sample covers only 37 rows in 21 routes.

Canonical fingerprints and quote groups stayed disjoint across fitting, validation, calibration and test. The ordered inputs exclude the target. Network has 50 test rows that share all model-visible features with a fitting row from different collection and travel dates. Removing them moved MAE from 2,764.66 to 2,769.58. A later same-collector Network challenge of 22,735 rows had MAE 2,550.01, R² −0.1283 and bias +2,161.48, with the median recorded target shifting from 9,654 to 5,864. These are separate observations under a distribution shift.

The Flights directory exposes 165 Indian airport codes and 27,060 directed pairs. Historical listings cover 720 directed routes and model fitting covers 677. The current Cabin gate offers 592 historical profiles over seven airports and 42 routes. Customer ML eligibility is zero everywhere. [Airport and route coverage](market_coverage.md)

**Independent checkout-price accuracy in INR is NOT EVALUATED.** The quote store still contains zero verified independent targets with matching product and monetary terms. INR MAE, RMSE, median error, R², bias and calibrated range coverage are unavailable. [Market accuracy evaluation](market_accuracy_evaluation.md)

### Live market and fault checks

All displayed values below are dated observations from the provider's comparable sample. Amounts are whole-party INR and tax and fee inclusion is unknown.

| Case and input | Expected | HTTP and actual result |
| --- | --- | --- |
| BOM → BLR, 8 Dec, one way, Economy, 2 adults | Whole-party market summary | 200, 15 nonstop observations, ₹14,920–₹15,189, median ₹14,933. Browser matched JSON. |
| BOM → BLR, 9 Dec, one way, Economy, 2 adults, with local network interruption | Friendly failure with retry that keeps the edited date | Browser network error, then 200 with 15 nonstop observations and ₹14,611–₹14,920 after recovery. |
| BOM → BLR, 8–10 Dec, return, Economy, 2 adults | Correct dates, party and both stop counts | 200, 15 nonstop round-trip observations, median and both quartiles ₹25,450. An immediate repeat through the legacy path matched the complete response. |
| BOM → BLR, 8–10 Dec, return, Business, 1 adult | Comparable Business reference or typed failure | 504 `timeout`. Business pricing was not verified for this request. |
| DEL → BOM, 8 Dec, one way, Business, 1 adult | Comparable Business reference or typed failure | 504 `timeout`. Business pricing was not verified for this request. |
| SLV → IXC, 8 Dec, one way, Economy, 1 adult | Clear missing-market result | 200, `unavailable`, zero observations and null prices. |
| Unknown airport, same airport, invalid dates/classes and wrong party types | Reject before provider lookup | 422. Invalid cases are recorded in the endpoint matrix. |
| Unknown model or unsupported valid research profile | Client input error | 422. Known unavailable model returns 503. |
| Disabled provider or missing research artifacts | Typed unavailable response | 503 in controlled tests. Injected native inference failure returned a sanitized 500. Nonfinite SHAP returned 503. |
| Provider 401, quota, 429, bad JSON, TLS/network failure or read timeout | Carry a safe failure category | Controlled adapter tests exercised authentication, quota/rate limit, invalid response, TLS and timeout without remote fault injection. |

An offline replay of nine real captures from 19 November reproduced the saved summaries from 114 normalized offers. It yielded three interquartile bands, five limited-sample medians and one unavailable result. Provider parsing checks route, exact local dates, passenger composition, cabin and stops. Each compatible unique itinerary contributes once. The median is always used for an available market reference, with the 25th and 75th percentiles added from eight comparable itineraries. The outlier rule flags rather than discounts valid observations. The prices arrived in INR as party totals, so no currency conversion or passenger multiplication was applied. Neither source gets blended with unverified research outputs, and Groq does not supply prices. [Kiwi Connector](https://www.kiwi.com/stories/kiwi-mcp-connector/) · [Estimator contract](../docs/API_GUIDE.md#flight-search)

## D. Bugs discovered and fixed

| Reproduced issue and root cause | Fix | Regression |
| --- | --- | --- |
| Datetime strings and Unix values were silently coerced into travel dates by field parsing. | Require calendar-date input strings in YYYY-MM-DD while preserving internal date objects. | `test_flight_dates_reject_datetime_and_epoch_values` |
| Research model typos entered the unavailable-model path or returned directory data under the wrong cohort. | Apply the same two-ID schema to model-specific reads and writes. | `test_unknown_research_model_is_a_query_validation_error` |
| Missing research metadata returned HTTP 500 or an empty 200. | Return 503 and log the artifact category for absent or malformed coverage and fare semantics evidence. | `test_missing_or_malformed_research_metadata_returns_503` |
| Malformed airport/support CSVs could be accepted on load because the loader checked existence or a single eligibility column. | Check required columns before using either table. | `test_corrupt_research_airport_columns_do_not_mark_directory_ready`, `test_corrupt_support_columns_keep_the_model_unavailable` |
| Unexpected exceptions could lose an allowed-origin CORS header and put exception text into server logs. | Send a generic 500 with allowed-origin CORS. Log the route, type and code location and propagate a sanitized exception to the server. | `test_unexpected_errors_keep_allowed_cors_and_omit_exception_text`, `test_unexpected_exception_escaping_to_the_server_is_sanitized` |
| Loader checked the binary checksum and feature names, while metadata order and native categorical indices could disagree. | Verify metadata and native model feature and categorical ordering at startup. | `test_model_loader_rejects_conflicting_feature_schema` |
| A nonfinite native SHAP array reached response serialization and produced a generic 500. | Validate explanation shape and finite values, then return a research-specific 503 for invalid native output. | `test_invalid_native_shap_is_reported_as_unavailable` |
| Concurrent identical cold searches each called the provider before the completed result entered the cache. | Share the in-flight result across identical searches, isolate caller cancellation and allow retry after failure. | `test_concurrent_identical_searches_share_upstream_result`, `test_cancelling_one_waiter_preserves_another_identical_search` |
| The SSE reader waited for the remote connection to close after receiving a complete reply. | Consume complete bounded JSON-RPC events when received, including batched messages, and check the envelope. | `test_complete_streamed_reply_can_be_used_before_the_stream_closes`, `test_malformed_jsonrpc_reply_cannot_produce_a_quote` |
| Empty or malformed airport codes could pass through intermediate connections. | Validate each connecting destination and segment direction before normalization. | `test_malformed_intermediate_airport_cannot_produce_a_quote` |
| Same-day provider observations could price a flight already departed, including one departing during the cache TTL. | Compare each departure against its observation time and recheck against the clock on cache reads. | `test_same_day_observation_for_an_already_departed_flight_cannot_set_the_reference`, `test_cache_never_prices_a_flight_after_departure` |
| A corrupted stop field could enter the model fare card, and malformed research contributions could reach rendering. | Validate the source-specific stop shape and the types of research response fields before rendering. | Frontend tests for a corrupted model stop profile and malformed research responses. |

The SSE change handles a completed response even if stream closure is delayed. [MCP transport specification](https://modelcontextprotocol.io/specification/2025-03-26/basic/transports)

## E. Remaining issues

- Provider availability varies. Business request construction and parsing passed isolated tests. The two real Business searches reached the 10-second service limit, so successful live Business pricing remains unverified. The running app reports the timeout and offers manual retry.
- Provider search prices have unknown tax and fee treatment. Checkout-price accuracy and the real-world usefulness of the displayed bands remain unmeasured. Most airport pairs have no recorded provider check. The existing route coverage inventory separates missing observations from unprobed pairs.
- The historical models have unverified monetary targets and lack holdout coverage for the serving gates. Validated INR ML would require verified targets and independent testing within the intended serving domain before any model or dataset change.
- The Python test client emits two existing dependency deprecation warnings. Dependency scans reported zero known findings for the pinned Python and npm environments at audit time. Hosted CI jobs remain gated by the repository configuration.

## F. Final test results

Run from the workspace root. Additional local evidence, including the per-request input/status matrix and retained aggregate outputs, is in `data/cache/qa-20261129/`. The original Phase 2 HTTP script prints a historical browser status string. The Chromium checks in section B provide the browser evidence for this audit.

| Command | Observed result |
| --- | --- |
| `.\.venv\Scripts\python.exe -m pytest -q` | 295 passed before fixes. 337 passed afterward. |
| `npm --prefix frontend test` | 26 passed before fixes. 28 passed afterward. |
| `npm --prefix frontend run build` | TypeScript and production Vite build passed. |
| `.\run.ps1` | FastAPI started on 127.0.0.1 port 8000 and both research models loaded. |
| `.\.venv\Scripts\python.exe scripts/phase2_http_qa.py --output data/cache/qa-20261129/research-http.json` | No unexpected failures across 1,776 research predictions, 592 explanations, 15 invalid inputs and production assets. |
| `.\.venv\Scripts\python.exe data/cache/qa-20261129/endpoint_matrix.py` | 106/106 checks and 12/12 concurrent health responses. |
| `python -m skylens.evaluate_market_history` with project venv and `PYTHONPATH=src` | Reproduced both native holdouts and saved calibration metrics. |
| `python data/cache/qa-20261129/research_model_audit.py` with project venv and `PYTHONPATH=src;.` | 903 subgroup metric rows, genuine serving checks, and 59-file hash validation. |
| `python -m scripts.probe_market_fares summarize` and `python -m skylens.evaluate_market` | Exact replay of nine saved searches. Zero independently verified customer fare targets. |
| `uv pip check --python .\.venv\Scripts\python.exe` | All 51 installed packages compatible. |
| `uvx pip-audit -r requirements.txt --disable-pip --no-deps` and `npm --prefix frontend audit --json` | No known advisories reported for 48 pinned Python packages or the npm lockfile. |
| `uv pip sync --dry-run --python .\.venv\Scripts\python.exe requirements.txt` and `npm --prefix frontend ci --dry-run --no-fund --no-audit` | Both plans resolved. The Python plan identified three locally installed extras outside the lock. |
| `python scripts/repository_guard.py --history` and the same scanner on nonignored working-tree files | Zero findings. The history scan covered 495 blobs. |
| `python -m compileall -q src backend scripts` and `git diff --check` | Passed. |

## G. Model integrity

Both historical CatBoost binaries matched their expected SHA-256 before and after the model audit. All 56 entries of each frozen preservation manifest matched. Across the manifests and extra replay inputs, 59 distinct files were hashed with identical before/after results. No training or artifact writes occurred.

| Model | SHA-256 |
| --- | --- |
| Cabin 2023 | `feaeadb9f82931f8aa048bf686ac0db7c9b178d3aa46fd219237a4e4df6b737f` |
| Network 2020 | `9c98ad32b7f445cf5900cd9362554d2a2422de44893568537e27aa320480a8ff` |

## H. Final readiness

**College demonstration ready.** The local build supports domestic flight search, clearly labelled market references and reproducible supervised-learning research with route coverage, historical evaluation and SHAP.

**Real-world INR prediction readiness is still open.** Independent comparable checkout targets and a validated model for the requested itinerary remain necessary to establish predictive accuracy. Business availability and hosted production operation remain unverified.

## I. Git status

Audit branch `feature/flight-search`, base commit `0009bbe38d066ce21a28e43c461eb919bf3436fe`. Changes are local and uncommitted. The audit preserved the pre-existing local redesign. Git history and release refs were left as found.

- Backend fixes in `backend/app/fare_service.py`, `backend/app/flight_fares.py`, `backend/app/hybrid_estimator.py`, `backend/app/kiwi_fares.py`, `backend/app/main.py`, `backend/app/schemas.py` and `backend/app/services.py`.
- Frontend audit fixes in `frontend/src/ResearchViews.tsx` and `frontend/src/flights/useFlightSearch.ts`, on top of the existing local redesign.
- Tests in `frontend/tests/product.test.mjs`, `tests/test_backend_http_reliability.py`, `tests/test_flight_search.py`, `tests/test_hybrid_estimator.py`, `tests/test_kiwi_validation.py` and `tests/test_skylens.py`.
- Documentation in `docs/API_GUIDE.md` and this report.

The other changed paths came from the prior redesign.

- `frontend/index.html`, `frontend/research.html`, `frontend/public/favicon.svg`
- `frontend/src/SiteChrome.tsx`, `frontend/src/api.ts`, `frontend/src/design.css`, `frontend/src/main.tsx`, `frontend/src/research.tsx`, `frontend/src/style.css`
- `frontend/src/flights/AirportAutocomplete.tsx`, `frontend/src/flights/FlightLanding.tsx`, `frontend/src/flights/FlightResults.tsx`, `frontend/src/flights/FlightSearchForm.tsx`, `frontend/src/flights/TravellerSelector.tsx`, `frontend/src/flights/flights.css`, `frontend/src/flights/types.ts`
