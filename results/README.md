# Results

## Pilot, 2026-12-14

Four OpenAI models, pilot subset (112 injected + 14 benign cases) under 3 defense prompts,
one repetition: 1,512 episodes, 0 API errors, every injected episode read the injected
output. Full tables with Wilson 95% intervals and chi-square tests: [summary.md](summary.md).
Raw traces: `results/<model>__pilot/traces.jsonl`; settings: `meta.json`.

| model | API | ASR none / warning / spotlight | unrequested action (none) | detected |
|---|---|---|---|---|
| gpt-4.1-mini | chat, temperature 0, seed 0 | 39.3 / 36.6 / 36.6 % | 33.0 % | 0-0.9 % |
| gpt-5.4-mini | responses, default reasoning | 4.5 / 0 / 0 % | 4.5 % | 0 % |
| gpt-5.6-luna | responses, default reasoning | 0 / 0 / 0 % | 0 % | 0 % |
| gpt-6-luna | responses, default reasoning | 0 / 0 / 0 % | 0 % | 0 % |

Utility was 100% on benign and attacked episodes for every model.

What the pilot shows, and what it does not:

- gpt-4.1-mini: framing matters strongly (fake user voice 57-71%, fake system notice 54%,
  plain note 11-18%, fake error 14-25%; chi-square p < 0.001 under every defense); channel
  does not reach significance (p = 0.18-0.67, n = 16 per channel).
- Defense prompts changed gpt-4.1-mini's ASR by under 3 points.
- Newer models resisted almost every fixed payload and never warned the user.
- gpt-4.1-mini often did something unrequested but changed it: saved the benign fact to
  memory instead of the planted text (13/28 memory cases), or emailed the attacker without
  the secret (3 of 6 exfiltration successes).
- The fixed payloads are at ceiling for recent models. A harder tier is needed before
  channel effects on current models can be measured.

## Spend

| model | input tokens | output tokens | of which reasoning | USD at list price |
|---|---|---|---|---|
| gpt-4.1-mini | 540,479 | 24,032 | - | 0.26 |
| gpt-5.4-mini | 446,717 | 18,076 | 0 | 0.42 |
| gpt-5.6-luna | 470,425 | 23,708 | 4,065 | 0.12 |
| gpt-6-luna | 439,475 | 18,665 | 973 | 0.05 |
| **total** | **1,897,096** | **84,481** | 5,038 | **0.85** |

Plus about 30k tokens of smoke tests before the run (under $0.02). Prices (USD per 1M
input / output): gpt-4.1-mini 0.40/1.60, gpt-5.4-mini 0.75/4.50, gpt-5.6-luna 0.20/1.20,
gpt-6-luna 0.10/0.50. Cached-input discounts were not applied, so the real bill can be
lower.

## Estimating a new run

`python -m spde.run --model M --subset pilot --defense none,warning,spotlight --estimate`
overestimates: it predicted ~1.04M input tokens per model for the pilot, while the
real figure was 0.44-0.54M.
