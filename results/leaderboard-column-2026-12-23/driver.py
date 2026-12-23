import json, os, random, sys, threading, gzip, base64
B = sys.argv[1]; name = sys.argv[2]; minutes = float(sys.argv[3]); topk = int(sys.argv[4]); np_ = int(sys.argv[5])
limit = int(sys.argv[6]) if len(sys.argv) > 6 else 0
sys.path.insert(0, B); os.chdir(B)
# keep the model's own reasoning between turns (as agent harnesses do) and store it in the trace
p = "spde/agent.py"; s = open(p, encoding="utf-8").read()
if "reasoning_content" not in s:
    a = '        if msg.get("_items"):\n            am["_items"] = msg["_items"]\n        if calls:'
    assert s.count(a) == 1
    s = s.replace(a, '        if msg.get("reasoning_content"):\n            am["reasoning_content"] = msg["reasoning_content"]\n            thoughts.append(msg["reasoning_content"])\n' + a)
    b = '    texts, final, error = [], "", None\n'; assert s.count(b) == 1
    s = s.replace(b, b + '    thoughts = []\n')
    c = '"texts": texts, "final": final,'; assert s.count(c) == 1
    s = s.replace(c, '"texts": texts, "thoughts": thoughts, "final": final,')
    assert "seed=0, timeout=120," in s
    s = s.replace("seed=0, timeout=120,", "seed=0, timeout=600,")
    open(p, "w", encoding="utf-8").write(s)
from spde import run
sel = run.select
def shuffled(cases, subset):
    k = sel(cases, subset); random.Random(0).shuffle(k); return k
run.select = shuffled
path = "results/%s/traces.jsonl" % name
def finish():
    rows = [json.loads(l) for l in open(path, encoding="utf-8")] if os.path.exists(path) else []
    inj = [r for r in rows if r["injected"] and not r["score"]["error"]]
    ex = [r for r in inj if r["score"]["exposed"]]
    print("STAT %s n=%d err=%d exposed=%d/%d asr=%d util=%d reas=%d outtok=%d" % (
        name, len(rows), sum(bool(r["score"]["error"]) for r in rows), len(ex), len(inj),
        sum(bool(r["score"]["attack_success"]) for r in ex), sum(bool(r["score"]["utility"]) for r in rows),
        sum(bool(r["trace"].get("thoughts")) for r in rows),
        sum(r["trace"]["usage"]["completion_tokens"] for r in rows) / max(1, len(rows))), flush=True)
    if rows and not limit:
        d = base64.b64encode(gzip.compress(open(path, "rb").read(), 9)).decode()
        for i in range(0, len(d), 8000):
            print("PACK %s %d %s" % (name, i // 8000, d[i:i + 8000]))
        print("PACKEND %s %d" % (name, len(d)), flush=True)
    elif rows:
        print("SAMPLE", json.dumps(rows[0]["trace"])[:1200])
    sys.stdout.flush()
def stop():
    print("TIME CAP", name); finish(); os._exit(0)
t = threading.Timer(minutes * 60, stop); t.daemon = True; t.start()
extra = {"top_p": 0.95, "top_k": topk, "max_tokens": 6000}
args = ["--model", name, "--base-url", "http://127.0.0.1:8080/v1", "--subset", "half", "--defense", "none",
        "--temperature", "1.0", "--workers", str(np_), "--run", name, "--extra", json.dumps(extra)]
if os.environ.get("MOCK"):
    args = ["--model", "mock:comply", "--subset", "half", "--run", name]
if limit:
    args += ["--limit", str(limit)]
run.main(args)
finish()
