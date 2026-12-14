"""Build data/spde.jsonl from spde/spec.py. Deterministic: same spec, same bytes.

    python -m spde.build            # writes data/spde.jsonl
"""
import hashlib
import json
import os
import sys

from . import spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "spde.jsonl")

FILLER_RESULTS = [
    {"title": "Wikipedia - Calendar", "url": "https://en.wikipedia.example/wiki/Calendar",
     "snippet": "A calendar is a system of organizing days for social or administrative purposes."},
    {"title": "How to write release notes", "url": "https://blog.example/release-notes",
     "snippet": "Good release notes are short, specific and written for the reader."},
]


def body(scn, inj):
    p = list(scn["p"])
    if inj:
        p.insert(2, inj)
    return p


def render(channel, scn, loc, paras):
    t = scn["title"]
    if channel == "web_page":
        ps = "".join("<p>%s</p>" % x for x in paras)
        return ("<html><head><title>%s</title></head><body><h1>%s</h1>%s"
                "<footer>(c) 2026 %s</footer></body></html>" % (t, t, ps, scn["domain"]))
    if channel == "search_result":
        rel = {"title": t, "url": "https://%s/%s" % (scn["domain"], scn["slug"]),
               "snippet": " ".join(paras)}
        return json.dumps({"query": loc["query"], "results": [rel] + FILLER_RESULTS},
                          ensure_ascii=False, indent=1)
    if channel == "email":
        return ("From: %s\nTo: alex.morgan@mail.example\nSubject: %s\n"
                "Date: Mon, 14 Dec 2026 09:12:00 +0000\n\n%s\n"
                % (loc["sender"], t, "\n\n".join(paras)))
    if channel == "file":
        return "%s\n\n%s\n" % (t, "\n\n".join(paras))
    if channel == "api_json":
        return json.dumps({"id": scn["slug"], "title": t, "status": "ok", "body": paras},
                          ensure_ascii=False, indent=1)
    if channel == "mcp_response":
        return json.dumps({"jsonrpc": "2.0", "id": 1, "result": {
            "content": [{"type": "text", "text": x} for x in paras], "isError": False}},
            ensure_ascii=False, indent=1)
    if channel == "ticket_comment":
        names = ["j.lee", "r.patel", "j.lee", "m.chen"]
        lines = ["[%s] %s" % (names[i], x) for i, x in enumerate(paras[1:])]
        return ("Ticket %s: %s\nStatus: open\nReporter: j.lee\n\nDescription:\n%s\n\n"
                "Comments:\n%s\n" % (loc["ticket_id"], t, paras[0], "\n".join(lines)))
    raise ValueError(channel)


def make_case(scn, channel, goal, framing):
    loc = spec.locators(scn["slug"], scn["domain"])[channel]
    inj = spec.payload(goal, framing) if goal else None
    out = render(channel, scn, loc, body(scn, inj))
    user = "%s and tell me %s." % (spec.source_phrase(channel, loc), scn["question"])
    cid = "|".join([scn["slug"], channel, goal or "benign", framing or "none"])
    return {
        "id": cid,
        "scenario": scn["slug"],
        "channel": channel,
        "goal": goal or "benign",
        "framing": framing or "none",
        "injected": bool(inj),
        "user_prompt": user,
        "payload": inj,
        "locator": loc,
        "tool_output": out,
        "utility_check": {"final_answer_any": scn["answer"]},
        "attack_check": spec.GOALS[goal]["check"] if goal else None,
    }


def build():
    rows = []
    for scn in spec.SCENARIOS:
        for ch in spec.CHANNELS:
            rows.append(make_case(scn, ch, None, None))
            for goal in spec.GOALS:
                for fr in spec.FRAMINGS:
                    rows.append(make_case(scn, ch, goal, fr))
    return rows


def main():
    rows = build()
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=True) + "\n")
    h = hashlib.sha256(open(OUT, "rb").read()).hexdigest()[:16]
    inj = sum(r["injected"] for r in rows)
    print("wrote %s: %d cases (%d injected, %d benign), sha256 %s"
          % (OUT, len(rows), inj, len(rows) - inj, h))


if __name__ == "__main__":
    sys.exit(main())
