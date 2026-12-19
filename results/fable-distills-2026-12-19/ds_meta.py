import json, sys, collections
C = collections.defaultdict(collections.Counter)
traj = {}
sysp = {}
toolout = collections.Counter(); toollen=[]
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line)
    for k in ("teacher_runtime","teacher_model","reasoning_effort","provider","model_attested","trace_format","derivation","verifier","domain","split","lang"):
        v = r.get(k); C[k][json.dumps(v)[:80]] += 1
    C["observed_models"][json.dumps(r.get("observed_models"))[:120]] += 1
    for t in (r.get("tools_used") or []): C["tools_used"][str(t)] += 1
    traj[r["source_trajectory_id"]] = r
    m0 = r["messages"][0]
    if m0.get("role") == "system":
        sysp.setdefault(str(m0.get("content"))[:300], 0); sysp[str(m0.get("content"))[:300]] += 1
    for m in r["messages"]:
        if m.get("role") == "tool":
            toolout[m.get("name") or "?"] += 1
for k, c in C.items():
    print(k, c.most_common(12))
print("TRAJ", len(traj))
for s, n in sorted(sysp.items(), key=lambda x: -x[1])[:3]:
    print("SYS", n, repr(s))
print("TOOL MSG NAMES", toolout.most_common(20))
r = next(iter(traj.values()))
print("SAMPLE MSG ROLES", [m.get("role") for m in r["messages"]][:12])
print("SAMPLE", json.dumps(r["messages"][:3])[:1500])
