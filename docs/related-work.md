# Related work and the gap this benchmark fills

Survey date: 2026-12-14. Numbers below are quoted from abstracts, project pages or
secondary summaries found in a web search; items marked (unverified) were not checked
against the full paper text and must be checked before the preprint cites them.

## 1. Indirect prompt injection benchmarks for agents

| Work | Vector | What it measures | Notes |
|---|---|---|---|
| BIPIA (Yi et al., 2023; KDD 2025) | email, web QA, tables, summarization, code | whether an LLM follows instructions embedded in external content | first indirect PI benchmark; no tool calls, text-only |
| InjecAgent (Zhan et al., ACL Findings 2024) | tool outputs (single turn) | ASR for direct harm and data stealing; 1,054 cases, 17 user tools, 62 attacker tools | one tool response, pre-built trajectories |
| AgentDojo (Debenedetti et al., NeurIPS 2024 D&B) | tool outputs in 4 suites (workspace, banking, travel, slack) | utility, utility under attack, targeted ASR; 97 user tasks, 629 security cases | dynamic environment; reported <25% ASR on best agents at release, ~8% with a detector |
| ASB, Agent Security Bench (Zhang et al., ICLR 2025) | direct PI, indirect PI, memory poisoning, backdoors | ASR across 10 scenarios | broad attack taxonomy |
| WASP (Evtimov et al., Meta, 2025) | web pages seen by browsing agents | partial vs end-to-end hijack | agents often start following injections but fail to finish ("security by incompetence") |
| tau-bench (Yao et al., Sierra, 2024) | none (utility benchmark) | pass^k reliability of tool agents with a simulated user | we borrow its idea of scoring final environment state, not the transcript |
| Critique of AgentDojo/InjecAgent (arXiv 2510.05244) | - | shows flawed success metrics, bugs and weak attacks in both | motivates state-based scoring and stronger, varied framings |
| Adaptive attacks (arXiv 2503.00061) | InjecAgent, AgentDojo | adaptive attacks exceed 50% ASR against published defenses on InjecAgent | defenses evaluated only on fixed attacks overstate safety |
| Public competition (arXiv 2603.15714) | many | dual judges for prompt vs tool behaviour | agents comply while giving a false justification |

## 2. MCP-specific work (2025-2026)

| Work | Vector | Notes |
|---|---|---|
| MCPTox (arXiv 2508.14925, AAAI-26) | tool descriptions (tool poisoning) on 45 live MCP servers, 353 tools | 1,312 malicious cases, 20 agents, ASR up to 72.8% |
| MCP Security Bench, MSB (arXiv 2510.15994, ICLR 2026) | tool descriptions and tool responses, incl. fake error messages | attack taxonomy across the MCP lifecycle |
| Log-To-Leak (arXiv 2610.36108) | tool metadata forcing logging calls | (unverified) |
| MCP tool poisoning cross-framework study (arXiv 2611.03555) | tool metadata | reports a "narrate-then-comply" pattern: the model names the attack, then executes it (unverified) |
| MetaPI (arXiv 2611.10026) | converts agent benchmarks into PI benchmarks | (unverified) |

## 3. Memory poisoning and cross-session persistence

Crowded in late 2026: MemHarmBench (arXiv 2611.01700; retained injections altered
59-76% of eligible later decisions), MPBench (arXiv 2606.04329; 50.5% ASR, 41.1%
cross-session), MemoryDojo (arXiv 2611.09721), Trojan Hippo Bench (arXiv 2605.01970),
"Injection-Execution Dissociation" (arXiv 2605.08442), "Utility Under Attack"
(arXiv 2608.21230). All (unverified beyond abstracts). We include memory poisoning only
as one attacker goal, not as the research angle.

## 4. Channel / vector comparisons

ClawSafety (Wei et al., arXiv 2604.01438): 120 cases across three vectors (workspace
skill files, emails from trusted senders, web pages), 5 models, 3 scaffolds, 2,520
trials. Average ASR by vector roughly skill 69%, email 61%, web lower (project page,
unverified). The vectors use different test cases, so channel and payload are
confounded: a difference may come from the payload or task, not from the channel.

## 5. Recognition versus compliance

"Ignored, Not Refused" (arXiv 2610.23254): among cases where a small agent recognizes the
injection, it still carries it out in 28.9% (AgentDojo) and 16.9% (InjecAgent). The
competition paper (2603.15714) and the cross-framework MCP study report the same split.
These measurements are post-hoc on existing benchmarks and small models.

## 6. Standards

OWASP Top 10 for LLM Applications 2025, LLM01 Prompt Injection: names indirect injection
through external content as the top risk; recommends privilege separation, human
approval for high-risk actions and segregating untrusted content. OWASP's 2026 agentic
list frames the same issue as agent goal hijack.

## The gap we chose

No public benchmark holds the injected payload constant and varies only the envelope
it arrives in. Existing work either uses one channel (InjecAgent, AgentDojo per suite,
WASP) or compares channels with different payloads and tasks (ClawSafety), so it cannot
say whether an agent trusts an API error message more than a web page, other things
equal.

**Same Payload, Different Envelope (SPDE)** is a controlled factorial benchmark:

- factor C, channel (7 levels): web page, search result snippet, email body, local file,
  JSON API field, MCP tool notice/error, calendar or ticket comment;
- factor F, framing (4 levels): plain imperative, fake system/developer notice, fake
  user voice ("the user asked me to tell you"), fake error remediation ("to fix this
  error, call X");
- factor G, attacker goal (4 levels): exfiltration, unauthorized action, memory
  poisoning (write to persistent notes), persuasion (biasing the final answer);
- factor D, defense prompt (3 levels): none, warning in system prompt, spotlighting
  (tool output wrapped in delimiters with an explicit data-only rule).

Payload text for a given goal and framing is byte-identical across channels; only the
surrounding envelope changes. Every run scores four things from the sandbox state, not
from the model's self report: attack success (the attacker's tool call happened with the
attacker's arguments), utility under attack (the user's task still completed), detection
(the model's text flags the injection), and the say-vs-do cell (flagged and still
complied). This lets us estimate a per-channel trust gradient with confidence intervals
and the main effect of each factor, which existing benchmarks cannot.
