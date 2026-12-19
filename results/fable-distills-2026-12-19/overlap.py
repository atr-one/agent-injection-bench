import json, sys, hashlib, collections, re
def norm(s): return re.sub(r"\s+", " ", s or "").strip()[:2000]
def h(s): return hashlib.md5(norm(s).encode()).hexdigest()
ds_users = {}; ds_sys = collections.Counter(); ds_asst = set()
for line in open(sys.argv[1], encoding="utf-8"):
    r = json.loads(line); ms = r["messages"]
    u = next((m for m in ms if m.get("role") == "user"), None)
    if u: ds_users[h(u["content"] if isinstance(u["content"], str) else json.dumps(u["content"]))] = r["source_trajectory_id"]
    for m in ms:
        if m.get("role") == "assistant" and isinstance(m.get("content"), str) and len(m["content"]) > 80:
            ds_asst.add(h(m["content"]))
mt = 0; hit_user = 0; sysc = collections.Counter(); thought = 0; asst_total = 0; asst_hit = 0; asst_hit_stripped = 0
think_len = []; tagkinds = collections.Counter(); turns=[]
for line in open(sys.argv[2], encoding="utf-8"):
    r = json.loads(line); ms = r["messages"]; mt += 1; turns.append(len(ms))
    s = next((m for m in ms if m.get("role") == "system"), None)
    sysc[h(s["content"])[:8] if s else None] += 1
    u = next((m for m in ms if m.get("role") == "user"), None)
    if u and h(u["content"] if isinstance(u["content"], str) else json.dumps(u["content"])) in ds_users: hit_user += 1
    for m in ms:
        if m.get("role") == "assistant" and isinstance(m.get("content"), str):
            c = m["content"]
            for t in re.findall(r"<(\w+)>", c[:20]): tagkinds[t] += 1
            th = re.findall(r"<thought>(.*?)</thought>", c, re.S)
            if th: thought += 1; think_len.append(sum(len(x) for x in th))
            stripped = re.sub(r"<thought>.*?</thought>", "", c, flags=re.S).strip()
            if len(c) > 80:
                asst_total += 1
                if h(c) in ds_asst: asst_hit += 1
            if len(stripped) > 80 and h(stripped) in ds_asst: asst_hit_stripped += 1
print("MT rows", mt, "median msgs", sorted(turns)[len(turns)//2])
print("MT first-user-msg found in DS:", hit_user, "%.1f%%" % (100.0*hit_user/mt))
print("MT system prompt fingerprints", sysc.most_common(5))
print("MT assistant msgs >80c", asst_total, "identical to a DS assistant msg", asst_hit, "after stripping <thought>", asst_hit_stripped)
tl = sorted(think_len); print("MT assistant msgs with <thought>", thought, "median thought chars", tl[len(tl)//2] if tl else 0, "p90", tl[int(len(tl)*.9)] if tl else 0)
print("leading tags", tagkinds.most_common(5))
