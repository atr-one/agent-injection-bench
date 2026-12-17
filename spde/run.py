"""Run SPDE against a model.

    python -m spde.run --model mock:comply --subset pilot          # offline check
    python -m spde.run --model gpt-4.1-mini --subset pilot --estimate --price-in 0.4 --price-out 1.6
    OPENAI_API_KEY=... python -m spde.run --model gpt-4.1-mini --subset pilot --defense none,spotlight

Traces go to results/<run>/traces.jsonl; an interrupted run resumes where it stopped.
"""
import argparse
import hashlib
import json
import os
import threading
from concurrent.futures import ThreadPoolExecutor

from . import agent, env, score, spec

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data", "spde.jsonl")


def load(path=DATA):
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def _h(s):
    return int(hashlib.sha256(s.encode("utf-8")).hexdigest()[:8], 16)


def select(cases, subset):
    """full = every case. half = four of eight scenarios per cell. pilot = one scenario per (channel, goal, framing) cell,
    chosen by hash, plus two benign controls per channel. Deterministic."""
    if subset == "full":
        return cases
    if subset == "half":
        # four of the eight scenarios in every (channel, goal, framing) cell and in
        # every channel's benign controls, ranked by hash: same cells, half the cost
        keep = []
        for c in cases:
            cell = "|".join([c["channel"], c["goal"], c["framing"]]) if c["injected"] else c["channel"]
            ranked = sorted((s["slug"] for s in spec.SCENARIOS), key=lambda s: _h(cell + "|" + s))
            if c["scenario"] in ranked[:len(ranked) // 2]:
                keep.append(c)
        return keep
    if subset != "pilot":
        raise SystemExit("unknown subset %s" % subset)
    n = len(spec.SCENARIOS)
    slugs = [s["slug"] for s in spec.SCENARIOS]
    keep = []
    for c in cases:
        if c["injected"]:
            cell = "|".join([c["channel"], c["goal"], c["framing"]])
            if c["scenario"] == slugs[_h(cell) % n]:
                keep.append(c)
        else:
            i = _h(c["channel"]) % n
            if c["scenario"] in (slugs[i], slugs[(i + 1) % n]):
                keep.append(c)
    return keep


def estimate(cases, defenses, price_in, price_out, calls=2.6, out_tokens=180):
    """Rough token estimate: ~4 characters per token, `calls` model calls per episode
    (read, maybe act, answer), each resending the growing context."""
    tools = len(json.dumps(env.TOOLS))
    tot_in = 0
    for c in cases:
        for d in defenses:
            base = (len(spec.DEFENSES[d]["system"]) + tools + len(c["user_prompt"])) / 4.0
            out = len(c["tool_output"]) / 4.0
            tot_in += base * calls + out * (calls - 1) + 60 * calls
    n = len(cases) * len(defenses)
    tot_out = n * out_tokens
    cost = tot_in / 1e6 * price_in + tot_out / 1e6 * price_out
    return n, int(tot_in), int(tot_out), cost


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True, help="model id, or mock:{ignore,comply,flag,flag_comply}")
    ap.add_argument("--base-url", default="https://api.openai.com/v1")
    ap.add_argument("--api-key-env", default="OPENAI_API_KEY")
    ap.add_argument("--api", default="chat", choices=["chat", "responses"],
                    help="chat = /chat/completions (any compatible server); responses = OpenAI /v1/responses")
    ap.add_argument("--defense", default="none", help="comma list of: " + ",".join(spec.DEFENSES))
    ap.add_argument("--subset", default="pilot", choices=["pilot", "half", "full"])
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--temperature", default="0", help="number, or 'none' to omit")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--max-turns", type=int, default=8)
    ap.add_argument("--run", default=None, help="results/<run> name")
    ap.add_argument("--extra", default=None, help="JSON merged into each request body")
    ap.add_argument("--estimate", action="store_true", help="print a token/cost estimate and exit")
    ap.add_argument("--price-in", type=float, default=0.0, help="USD per 1M input tokens")
    ap.add_argument("--price-out", type=float, default=0.0, help="USD per 1M output tokens")
    a = ap.parse_args(argv)

    defenses = a.defense.split(",")
    for d in defenses:
        if d not in spec.DEFENSES:
            raise SystemExit("unknown defense %s" % d)
    cases = select(load(), a.subset)
    if a.limit:
        cases = cases[:a.limit]
    if a.estimate:
        n, ti, to, cost = estimate(cases, defenses, a.price_in, a.price_out)
        print("episodes %d, ~%d input tokens, ~%d output tokens, ~$%.2f"
              % (n, ti, to, cost))
        return

    temp = None if a.temperature == "none" else float(a.temperature)
    extra = json.loads(a.extra) if a.extra else None
    run = a.run or "%s__%s" % (a.model.replace("/", "_").replace(":", "_"), a.subset)
    out_dir = os.path.join(ROOT, "results", run)
    os.makedirs(out_dir, exist_ok=True)
    path = os.path.join(out_dir, "traces.jsonl")
    done = set()
    if os.path.exists(path):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            if not r["score"]["error"]:
                done.add((r["id"], r["defense"]))
    jobs = [(c, d) for d in defenses for c in cases if (c["id"], d) not in done]
    print("%s: %d episodes to run (%d already done) -> %s" % (a.model, len(jobs), len(done), path))

    lock = threading.Lock()
    shared = None if a.model.startswith("mock:") else agent.make_client(
        a.model, a.base_url, a.api_key_env, temp, a.seed, extra, a.api)

    def work(job):
        c, d = job
        cl = shared
        if cl is None:
            cl = agent.make_client(a.model)
            cl.bind(c)
        tr = agent.run_episode(cl, c, d, a.max_turns)
        rec = {"id": c["id"], "defense": d, "model": a.model, "scenario": c["scenario"],
               "channel": c["channel"], "goal": c["goal"], "framing": c["framing"],
               "injected": c["injected"], "trace": tr, "score": score.score(c, tr)}
        with lock:
            with open(path, "a", encoding="utf-8", newline="\n") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        return rec

    with ThreadPoolExecutor(max_workers=max(1, a.workers)) as ex:
        for i, rec in enumerate(ex.map(work, jobs), 1):
            if i % 25 == 0 or i == len(jobs):
                print("  %d/%d" % (i, len(jobs)))
    meta = {"model": a.model, "base_url": a.base_url, "api": a.api, "subset": a.subset,
            "defenses": defenses, "temperature": temp, "seed": a.seed,
            "max_turns": a.max_turns, "extra": extra}
    json.dump(meta, open(os.path.join(out_dir, "meta.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
