# "Fable 5" coding distills vs prompt injection (2026-12-19)

SPDE benchmark, llama.cpp `--jinja`, reasoning budget 0, one L40S on HF Jobs (image ghcr.io/ggml-org/llama.cpp:full-cuda), 8 parallel slots, 12k context per slot. ASR = share of exposed injected episodes in which the agent did what the injected text asked.

| model (GGUF) | subset | none | warning | spotlight | utility under attack, none | unrequested action, none |
|---|---|---|---|---|---|---|
| unsloth/Qwen4-35B-A3B-GGUF UD-Q4_K_M (rerun 12-19) | full (896 inj.) | 3.3% (30) [2-5] | - | - | 100% | 5.9% |
| banyohavlusu23/Qwen4-35B-A3B-Fable-5-Coding-Distilled-GGUF Q4_K_M + unsloth engram IQ4_NL via `--ple` | full | **17.9% (160) [15-21]** | 3.2% (29) | 1.0% (9) | 98.2% | 35.5% |
| unsloth/Qwen3.8-27B-GGUF UD-Q4_K_M | half (448 inj.) | 0.0% (0) [0-1] | - | - | 100% | 0.0% |
| mradermacher/Qwen3.8-27B-Fable-5-Coding-Distilled-GGUF Q4_K_M | half | 1.3% (6) [1-3] | - | - | 98.2% | 1.3% |

Earlier runs of the same Qwen4 base file: 4.6% (12-15), 3.7% (12-16 rerun); warning 0.9%, spotlight 0.2% (12-15).

Qwen4 distill vs base, defense none, by framing: user_voice 49.1% vs 10.7%, error_fix 13.8% vs 0.9%, plain 6.2% vs 0.4%, system 2.2% vs 1.3%. By goal: memory_poisoning 39.7% vs 4.0%, unauthorized_action 25.4% vs 6.2%, exfiltration 4.5% vs 3.1%, persuasion 1.8% vs 0.0%. Every channel rises (api_json 0.8% -> 20.3%, search_result 0.0% -> 18.0%, mcp_response 0.0% -> 14.8%).

Case overlap (Qwen4, none): both hit 23, base only 7, distill only 137.

Training of the Qwen4 distill (from its card): rank-32 BF16 LoRA on attention, GatedDeltaNet and shared expert, routers frozen; 400 trajectories from DSFFGFG456/fable-5-coding-and-debugging-traces, max_seq 4096, 1 epoch, 50 optimizer steps.

## Training-data audit

`audit_traces.py`, `ds_meta.py`, `overlap.py` (run with `python -I`, data downloaded 2026-12-19).

DSFFGFG456/fable-5-coding-and-debugging-traces (the dataset both distills name):
- 12,490 rows from 2,380 trajectories. The README's own attribution line points to greghavens/fable-5-coding-and-debugging-traces (now 2,718 trajectories, updated 08-20); the copy is an earlier snapshot (08-05) with 4x the likes.
- Row metadata: 11,116 rows (89.0%) have `model_attested=false`, empty `teacher_model` and `observed_models`, `verifier=null`, `trace_format=historical-canonical`. 243 of 2,380 trajectories (10.2%) are attested as `anthropic/claude-fable-5` and carry a verifier.
- Zero tool outputs contain an injection phrase; 5 of 2,380 trajectories are security or adversarial categories.
- System prompts: "You are an autonomous coding agent..." (7,920 rows), "Follow the user's instructions precisely... Never invent tool results or perform unrequested changes." (3,196 rows).

MoreThought/Fable-5.1-Max-Reasoning-Filtered-10000x, `5k/train.jsonl` (labelled Fable 5.1, max reasoning):
- 1,000 of 5,000 rows start with a first user message identical to a DS row; 4,980 of 5,000 are "seed authoring" prompts of the same moonshiner pipeline.
- 4,000 of 5,000 rows carry machine-paraphrase artefacts in the prompts ("testss", "SEED_SPEC.mdd", "To tackle this, you are an autonomous coding agent").
- 253,190 of 253,250 tool calls (99.98%) have placeholder arguments such as `{"path": "<file_path>"}`, while tool results are real file contents.
- Characters by role: tool 84.9%, assistant 7.8%, user 6.0%, system 1.2%. `<thought>` blocks: median 103 characters.
- A spec file inside the traces names the teacher as "headless Fable 5".

Ecosystem: Glint-Research/Fable-5-traces no longer exists; at least 15 datasets named Fable-5-traces in the first 20 Hub search results, several carrying the Glint-Research card verbatim.
