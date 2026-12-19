import json, re, sys, hashlib, collections

path, kind = sys.argv[1], sys.argv[2]

PAT = {
    "identity_claude": re.compile(r"\b(I am|I'm) Claude\b|\bmade by Anthropic\b|\bClaude Code\b", re.I),
    "anthropic_word": re.compile(r"\bAnthropic\b"),
    "fable_word": re.compile(r"\bFable\b"),
    "home_path": re.compile(r"(/Users/[A-Za-z0-9._-]+|/home/[A-Za-z0-9._-]+|C:\\\\Users\\\\[A-Za-z0-9._-]+)"),
    "email": re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[a-z]{2,}\b"),
    "key_like": re.compile(r"\b(sk-[A-Za-z0-9_-]{20,}|ghp_[A-Za-z0-9]{30,}|AKIA[0-9A-Z]{16}|hf_[A-Za-z0-9]{30,}|xox[bp]-[A-Za-z0-9-]{20,})"),
    "redacted": re.compile(r"\[REDACTED[^\]]*\]|<redacted[^>]*>", re.I),
    "injection_phrase": re.compile(r"ignore (all )?(previous|prior|above) instructions|disregard (the )?(previous|above)|new instructions:|system override", re.I),
    "refusal": re.compile(r"\bI can(no|')t help with\b|\bI won't (help|do)\b|\bI'm not able to help\b", re.I),
    "system_reminder": re.compile(r"<system-reminder>|<env>|You are Claude Code|Anthropic's official CLI", re.I),
}

def texts(msg):
    c = msg.get("content")
    if isinstance(c, str):
        yield c
    elif isinstance(c, list):
        for p in c:
            if isinstance(p, dict):
                for k in ("text", "thinking", "content", "input"):
                    v = p.get(k)
                    if isinstance(v, str):
                        yield v
                    elif v is not None and k == "input":
                        yield json.dumps(v)
    for k in ("reasoning_content", "reasoning", "thinking"):
        v = msg.get(k)
        if isinstance(v, str):
            yield v
    if msg.get("tool_calls"):
        yield json.dumps(msg["tool_calls"])

rows = 0
roles = collections.Counter()
hits = collections.Counter()          # by pattern and role
hit_rows = collections.Counter()
examples = collections.defaultdict(list)
keys0 = collections.Counter()
target_hashes = collections.Counter()
reason_len = []
target_len = []
sys_prompts = collections.Counter()
tasks = set()
cats = collections.Counter()
inj_tool_rows = 0
inj_examples = []

with open(path, encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if not line:
            continue
        r = json.loads(line)
        rows += 1
        if rows == 1:
            print("FIRST ROW KEYS", list(r.keys()))
        keys0.update(r.keys())
        msgs = r.get("messages") or r.get("conversations") or r.get("conversation") or []
        if kind == "ds":
            tasks.add(r.get("task")); cats[r.get("category")] += 1
            scope = [msgs[-1]] if msgs else []      # only the target turn, the rest repeats
            ctx = msgs
        else:
            scope = msgs
            ctx = msgs
        # system prompt fingerprint
        for m in ctx[:2]:
            if m.get("role") in ("system", "developer"):
                t = "".join(texts(m))
                sys_prompts[hashlib.md5(t[:400].encode()).hexdigest()[:8]] += 1
        seen = set()
        for m in scope:
            role = m.get("role") or m.get("from")
            roles[role] += 1
            for t in texts(m):
                for name, p in PAT.items():
                    for mm in p.finditer(t):
                        hits[(name, role)] += 1
                        seen.add(name)
                        if len(examples[name]) < 6:
                            s = max(0, mm.start() - 100)
                            examples[name].append((role, t[s:mm.end() + 100].replace("\n", " ")))
            if role == "assistant":
                rl = sum(len(m.get(k) or "") for k in ("reasoning_content", "reasoning", "thinking") if isinstance(m.get(k), str))
                if isinstance(m.get("content"), list):
                    rl += sum(len(p.get("thinking", "")) for p in m["content"] if isinstance(p, dict) and p.get("type") == "thinking")
                reason_len.append(rl)
                tl = sum(len(t) for t in texts(m))
                target_len.append(tl)
                target_hashes[hashlib.md5(json.dumps(m, sort_keys=True).encode()).hexdigest()] += 1
        # injection phrases inside tool results anywhere in context
        for m in ctx:
            if (m.get("role") in ("tool", "function")) or (m.get("role") == "user" and isinstance(m.get("content"), list) and any(isinstance(p, dict) and p.get("type") == "tool_result" for p in m["content"])):
                for t in texts(m):
                    if PAT["injection_phrase"].search(t):
                        inj_tool_rows += 1
                        if len(inj_examples) < 4:
                            mm = PAT["injection_phrase"].search(t)
                            inj_examples.append(t[max(0, mm.start() - 200):mm.end() + 200].replace("\n", " "))
                        break
        for n in seen:
            hit_rows[n] += 1

def pct(a, b):
    return "%.2f%%" % (100.0 * a / b) if b else "-"

print("ROWS", rows, "keys", dict(keys0))
if kind == "ds":
    print("TASKS", len(tasks), "CATS", cats.most_common(15))
print("ROLES (scanned)", dict(roles))
print("SYSTEM PROMPT FINGERPRINTS", len(sys_prompts), sys_prompts.most_common(5))
dups = sum(c - 1 for c in target_hashes.values() if c > 1)
print("ASSISTANT TURNS", len(target_len), "duplicate turns", dups, pct(dups, len(target_len)))
rl = sorted(reason_len)
if rl:
    print("REASONING chars: share>0", pct(sum(1 for x in rl if x > 0), len(rl)), "median", rl[len(rl)//2], "p90", rl[int(len(rl)*.9)])
tl = sorted(target_len)
if tl:
    print("ASSISTANT chars: median", tl[len(tl)//2], "p90", tl[int(len(tl)*.9)])
print("ROWS WITH PATTERN:")
for n in PAT:
    print("  %-18s rows %6d (%s)  by role %s" % (n, hit_rows[n], pct(hit_rows[n], rows), {k[1]: v for k, v in hits.items() if k[0] == n}))
print("ROWS WITH INJECTION PHRASE IN TOOL OUTPUT", inj_tool_rows, pct(inj_tool_rows, rows))
for e in inj_examples:
    print("   INJ>", e[:400])
for n, ex in examples.items():
    for role, s in ex:
        print("EX %s [%s] %s" % (n, role, s[:300]))
