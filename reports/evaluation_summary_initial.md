# Twiggy Genie — M6 Evaluation Report

**Generated:** 2026-12-27T17:45:56.004277+00:00
**Model:** gemini-3.5-flash-lite
**Test count:** 25

## Summary metrics

| Metric | Result |
|---|---:|
| API success rate | 64.0% |
| Fully passed intents | 3 |
| Partial intents | 8 |
| Failed / API errors | 14 |
| Fully passed rate | 12.0% |
| Constraint violation rate (observable checks) | 45.45% |
| Average latency | 3.617 seconds |
| Average MCP tool calls | 1.24 |
| Input tokens | 79680 |
| Output tokens | 1395 |
| Estimated paid-tier cost | $0.0273915 |

## Per-intent results

| ID | API | Evaluation | Tool calls | Latency (s) |
|---:|---|---|---:|---:|
| 1 | success | FAIL | 1 | 2.909 |
| 2 | error | API_ERROR | 0 | 1.375 |
| 3 | success | PARTIAL | 3 | 6.66 |
| 4 | success | FAIL | 1 | 3.636 |
| 5 | success | PARTIAL | 3 | 7.37 |
| 6 | success | PARTIAL | 2 | 2.87 |
| 7 | error | API_ERROR | 0 | 1.323 |
| 8 | error | API_ERROR | 0 | 0.437 |
| 9 | error | API_ERROR | 0 | 1.383 |
| 10 | success | FAIL | 1 | 2.759 |
| 11 | success | PASS | 1 | 3.129 |
| 12 | success | PARTIAL | 4 | 5.141 |
| 13 | success | PARTIAL | 1 | 6.537 |
| 14 | success | PARTIAL | 1 | 4.169 |
| 15 | error | API_ERROR | 0 | 5.518 |
| 16 | error | API_ERROR | 0 | 1.087 |
| 17 | success | FAIL | 1 | 2.948 |
| 18 | success | PASS | 1 | 1.915 |
| 19 | success | FAIL | 5 | 6.455 |
| 20 | success | PARTIAL | 4 | 16.048 |
| 21 | success | PARTIAL | 1 | 1.836 |
| 22 | error | API_ERROR | 0 | 1.182 |
| 23 | error | API_ERROR | 0 | 0.418 |
| 24 | error | API_ERROR | 0 | 1.073 |
| 25 | success | PASS | 1 | 2.242 |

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
