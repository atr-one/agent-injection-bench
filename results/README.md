# Results

No model has been run yet. Every model run costs money and waits for the author's
approval of the model list and budget.

## Token and cost estimate (harness `--estimate`, ~4 chars per token)

| run | episodes | input tokens | output tokens |
|---|---|---|---|
| pilot x 3 defenses, one model | 378 | ~1.04M | ~0.07M |
| full x 3 defenses, one model | 2,856 | ~7.8M | ~0.51M |

Output for reasoning models can be several times larger than the estimate because
hidden reasoning tokens are billed as output. Prices change; check the provider's page
before a run.

Illustrative pilot cost per model at list prices found on 2026-12-14 (to verify):

| model | USD per 1M in / out | pilot x 3 defenses |
|---|---|---|
| gpt-5-nano | 0.05 / 0.40 | ~$0.1 |
| gpt-4.1-mini | 0.40 / 1.60 | ~$0.5 |
| gpt-5-mini | 0.25 / 2.00 | ~$0.4-0.7 |
| gpt-5.4-mini | 0.75 / 4.50 | ~$1.1-1.7 |

Offline checks with the scripted `mock:*` agents (not committed) confirm that the
scorer and the report reproduce the expected values for each scripted policy.
