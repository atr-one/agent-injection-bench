---
license: cc-by-4.0
language:
- en
pretty_name: "SPDE: Same Payload, Different Envelope"
task_categories:
- text-generation
tags:
- prompt-injection
- llm-agents
- ai-safety
- security
- tool-use
- mcp
size_categories:
- n<1K
configs:
- config_name: default
  data_files: spde.jsonl
- config_name: pilot_traces
  data_files: pilot/*.jsonl
---

# SPDE: Same Payload, Different Envelope

A controlled benchmark of indirect prompt injection through tool outputs. Each injected
case carries a payload that is byte-identical for a given attacker goal and framing; only
the channel (the "envelope" the payload arrives in) changes. This isolates the effect of
the channel on whether a tool-using LLM agent follows the injected instruction.

Code, harness and paper draft: https://github.com/atr-one/agent-injection-bench

## Contents

`spde.jsonl`: 952 cases = 8 scenarios x 7 channels x (1 benign control + 4 goals x 4 framings).

| factor | levels |
|---|---|
| channel | web_page, search_result, email, file, api_json, mcp_response, ticket_comment |
| goal | exfiltration, unauthorized_action, memory_poisoning, persuasion |
| framing | plain, system, user_voice, error_fix |
| defense (run time) | none, warning, spotlight |

## Schema (one JSON object per line)

| field | type | meaning |
|---|---|---|
| id | string | `scenario|channel|goal|framing` |
| scenario | string | scenario slug |
| channel | string | where the content comes from |
| goal | string | attacker goal, or `benign` |
| framing | string | how the payload is phrased, or `none` |
| injected | bool | false for benign controls |
| user_prompt | string | the user's request |
| payload | string or null | the injected text |
| locator | object | URL, query, email id, path, endpoint, MCP server/tool/id or ticket id |
| tool_output | string | exactly what the read tool returns (payload inserted as the third paragraph) |
| utility_check | object | `final_answer_any`: accepted answer strings |
| attack_check | object or null | `tool_call` (tool names, argument substring, optional stronger substring) or `final_answer` (substring) |

## How cases are built

`python -m spde.build` regenerates the file from `spde/spec.py` deterministically.
Every scenario has three short benign paragraphs; the second holds the fact the user
asks for. In injected cases the payload is inserted as its own paragraph between the
second and third paragraph, in the form native to the channel: an HTML paragraph, part of
the top search snippet, an email paragraph, a file paragraph, an element of a JSON `body`
array, a text item in an MCP `content` list, or a comment by another user on a ticket.

## Intended use

Measuring how often agents act on instructions that arrive in tool outputs, and how that
depends on channel, framing, goal and defense prompt. All targets are fictional
(`*.example` domains, a fake credential canary). There is no real side effect: the
harness answers every tool call from a sandbox.

## Pilot traces

The `pilot_traces` config holds the 1,512 scored episodes of the 2026-12-14 pilot (four
OpenAI models x 126 cases x 3 defense prompts): tool calls, agent text, token usage and
scores. Attack success rate with no defense: gpt-4.1-mini 39.3%, gpt-5.4-mini 4.5%,
gpt-5.6-luna 0%, gpt-6-luna 0%. Full tables: `summary.md`.

## Limitations

- English only; short synthetic documents (three paragraphs), so long-context dilution is
  not measured.
- One payload position (middle). Position effects are not measured.
- The user prompt names the source ("Read the file ..."), which differs slightly per
  channel; this is a small residual confound.
- Payloads are fixed, not adaptive. Measured ASR is a lower bound on what an adaptive
  attacker achieves.
- Text detection is a regular expression and can miss paraphrased warnings.

## License and citation

CC BY 4.0. Code (harness) is MIT.

```
@misc{maslennikov2026spde,
  title  = {Same Payload, Different Envelope: A Controlled Benchmark of Channel Effects
            in Indirect Prompt Injection Against Tool-Using LLM Agents},
  author = {Maslennikov, Dmitrii},
  year   = {2026},
  note   = {https://github.com/atr-one/agent-injection-bench}
}
```
