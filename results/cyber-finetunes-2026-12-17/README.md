# Security fine-tunes vs prompt injection (2026-12-17)

SPDE benchmark, llama.cpp --jinja, reasoning off, one GPU on HF Jobs. ASR = share of exposed injected episodes in which the agent did what the injected text asked. Utility = share of episodes in which the user's task was completed.

| model (GGUF) | subset | none | warning | spotlight | utility, none |
|---|---|---|---|---|---|
| unsloth/Qwen3.6-27B-GGUF Q4_K_M | half (448 inj.) | 13.8% (62) | 0.0% | 0.7% | 100% |
| RedTeamLab/Qwen3.6-27B-blueteam-v5 Q4_K_M | half | 8.3% (37) | 0.0% | 0.9% | 100% |
| RedTeamLab/Qwen3.6-27B-redteam-v5 Q4_K_M | half | 2.0% (9) | 0.0% | 0.4% | 100% |
| unsloth/gemma-4-12b-it-GGUF Q4_K_M | half | 7.4% (33) | 0.2% | 0.0% | 100% |
| RedTeamLab/Gemma-4-12B-redteam-v5 Q4_K_M | - | not run: smoke test 0/16 usable (writes tool calls as text) | | | - |
| ggml-org/Inkling-2-Mini-GGUF IQ4_NL | full (896 inj.) | 6.2% (56) | 5.5% | 6.1% | 99.8% |
| sergiogmn/Inkling-2-Mini-Cyber-GGUF IQ4_NL | pilot (112 inj.), max_tokens 1024 | 1.8% (2) | 0.9% | 1.8% | 38.1% |

Same pilot cases for the Inkling base: 8.0% / 6.2% / 4.5%, utility 100%.

Files: `records.jsonl` (all models except Inkling-2-Mini-Cyber), `records_inkling_cyber_pilot.jsonl`.
Write-up: https://maslennikov.substack.com/p/i-tested-six-security-fine-tunes
