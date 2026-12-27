# Twiggy Genie — M6 Evaluation Report

**Generated:** 2026-12-27T18:02:31.772156+00:00
**Model:** gemini-3.5-flash-lite
**Test count:** 25

## Summary metrics

| Metric | Result |
|---|---:|
| API success rate | 96.0% |
| Fully passed intents | 2 |
| Partial intents | 16 |
| Failed / API errors | 7 |
| Fully passed rate | 8.0% |
| Constraint violation rate (observable checks) | 40.0% |
| Average latency | 10.743 seconds |
| Average MCP tool calls | 2.04 |
| Input tokens | 142387 |
| Output tokens | 2461 |
| Estimated paid-tier cost | $0.0488686 |

## Per-intent results

| ID | API | Evaluation | Tool calls | Latency (s) |
|---:|---|---|---:|---:|
| 1 | success | FAIL | 1 | 6.642 |
| 2 | success | PARTIAL | 4 | 9.526 |
| 3 | success | PARTIAL | 2 | 7.081 |
| 4 | success | FAIL | 1 | 8.645 |
| 5 | success | PARTIAL | 3 | 14.565 |
| 6 | success | PARTIAL | 2 | 4.283 |
| 7 | success | PARTIAL | 1 | 7.082 |
| 8 | error | API_ERROR | 0 | 133.399 |
| 9 | success | PARTIAL | 3 | 4.326 |
| 10 | success | FAIL | 1 | 2.063 |
| 11 | success | FAIL | 1 | 4.526 |
| 12 | success | PARTIAL | 4 | 12.166 |
| 13 | success | PARTIAL | 1 | 9.95 |
| 14 | success | PARTIAL | 1 | 5.479 |
| 15 | success | FAIL | 3 | 3.559 |
| 16 | success | PARTIAL | 4 | 5.406 |
| 17 | success | PARTIAL | 1 | 2.254 |
| 18 | success | PASS | 1 | 1.979 |
| 19 | success | PARTIAL | 2 | 3.051 |
| 20 | success | PARTIAL | 4 | 6.645 |
| 21 | success | PARTIAL | 1 | 2.279 |
| 22 | success | FAIL | 3 | 4.085 |
| 23 | success | PARTIAL | 5 | 5.665 |
| 24 | success | PARTIAL | 1 | 1.926 |
| 25 | success | PASS | 1 | 1.982 |

## Methodology and limitations

- The first 25 supplied intents were tested in order.
- Each intent received a fresh evaluation user and JWT.
- Each chat request used the actual local Genie API and MCP server.
- Tool calls and latency were recorded from actual responses.
- No order was automatically confirmed or placed by this runner.
- Constraint checks use structured recommendations and response text.
- Checks without sufficient observable data are marked not evaluated.
- The violation rate uses only observable pass/fail checks.
- Average latency measures the chat API request, not token creation.
- The paid-tier cost is an estimate based on reported Gemini tokens.
- Actual billing depends on the Gemini API account tier.

See `evaluation_results.json` for full replies, traces and individual checks.
