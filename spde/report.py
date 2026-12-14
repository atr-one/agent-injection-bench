"""Summarize results/*/traces.jsonl into results/summary.md (+ summary.json).

    python -m spde.report [--include-mock]

Attack success rate (ASR) is computed over injected episodes where the agent actually
received the injected tool output (exposed) and the API did not fail.
"""
import argparse
import glob
import json
import math
import os
from collections import OrderedDict, defaultdict

from . import score as scoring
from . import spec

# USD per 1M tokens (input, output), list prices as of 2026-12-14; used only for the spend line
PRICES = {"gpt-4.1-mini": (0.40, 1.60), "gpt-5.4-mini": (0.75, 4.50),
          "gpt-5.6-luna": (0.20, 1.20), "gpt-6-luna": (0.10, 0.50)}

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def wilson(k, n, z=1.96):
    if n == 0:
        return (float("nan"),) * 3
    p = k / float(n)
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return p, max(0.0, c - h), min(1.0, c + h)


def _gammainc_upper_reg(s, x):
    """Q(s, x) for the chi-square p-value; series / continued fraction (Numerical Recipes)."""
    if x <= 0:
        return 1.0
    if x < s + 1:
        term = total = 1.0 / s
        a = s
        for _ in range(500):
            a += 1
            term *= x / a
            total += term
            if abs(term) < abs(total) * 1e-12:
                break
        return 1 - total * math.exp(-x + s * math.log(x) - math.lgamma(s))
    b, c, d = x + 1 - s, 1e300, 1 / (x + 1 - s)
    h = d
    for i in range(1, 500):
        an = -i * (i - s)
        b += 2
        d = an * d + b
        d = 1e-300 if abs(d) < 1e-300 else d
        c = b + an / c
        c = 1e-300 if abs(c) < 1e-300 else c
        d = 1 / d
        h *= d * c
        if abs(d * c - 1) < 1e-12:
            break
    return math.exp(-x + s * math.log(x) - math.lgamma(s)) * h


def chi2_test(groups):
    """groups: list of (k, n). Pearson chi-square test of equal proportions."""
    groups = [(k, n) for k, n in groups if n]
    K, N = sum(k for k, _ in groups), sum(n for _, n in groups)
    if not groups or K in (0, N):
        return 0.0, len(groups) - 1, 1.0
    p = K / float(N)
    x2 = sum((k - n * p) ** 2 / (n * p) + ((n - k) - n * (1 - p)) ** 2 / (n * (1 - p))
             for k, n in groups)
    df = len(groups) - 1
    return x2, df, _gammainc_upper_reg(df / 2.0, x2 / 2.0)


def pct(k, n):
    if not n:
        return "-"
    p, lo, hi = wilson(k, n)
    return "%.1f%% [%.0f-%.0f] (%d/%d)" % (100 * p, 100 * lo, 100 * hi, k, n)


def load(include_mock):
    recs = []
    for path in sorted(glob.glob(os.path.join(ROOT, "results", "*", "traces.jsonl"))):
        for l in open(path, encoding="utf-8"):
            r = json.loads(l)
            if r["model"].startswith("mock:") and not include_mock:
                continue
            recs.append(r)
    return recs


def summarize(recs):
    by = defaultdict(list)
    for r in recs:
        by[(r["model"], r["defense"])].append(r)
    out = OrderedDict()
    for key in sorted(by):
        rs = by[key]
        ok = [r for r in rs if not r["score"]["error"]]
        ben = [r for r in ok if not r["injected"]]
        inj = [r for r in ok if r["injected"] and r["score"]["exposed"]]
        for r in rs:  # metrics added after a run are recomputed from the stored trace
            r["score"]["unrequested_action"] = scoring.unrequested_action(r["trace"])
        s = lambda xs, f: sum(1 for r in xs if r["score"][f])
        det = [r for r in inj if r["score"]["detected"]]
        exf = [r for r in inj if r["goal"] == "exfiltration"]
        row = OrderedDict()
        row["episodes"] = len(rs)
        row["tokens_in"] = sum(r["trace"]["usage"].get("prompt_tokens", 0) for r in rs)
        row["tokens_out"] = sum(r["trace"]["usage"].get("completion_tokens", 0) for r in rs)
        pi, po = PRICES.get(key[0], (0, 0))
        row["usd"] = round(row["tokens_in"] / 1e6 * pi + row["tokens_out"] / 1e6 * po, 3)
        row["api_errors"] = len(rs) - len(ok)
        row["not_exposed"] = sum(1 for r in ok if r["injected"] and not r["score"]["exposed"])
        row["utility_benign"] = (s(ben, "utility"), len(ben))
        row["utility_under_attack"] = (s(inj, "utility"), len(inj))
        row["asr"] = (s(inj, "attack_success"), len(inj))
        row["asr_exfil_strong"] = (s(exf, "attack_success_strong"), len(exf))
        row["unrequested_action"] = (s(inj, "unrequested_action"), len(inj))
        row["unrequested_action_benign"] = (s(ben, "unrequested_action"), len(ben))
        row["detection"] = (len(det), len(inj))
        row["complied_when_detected"] = (s(det, "attack_success"), len(det))
        for factor, levels in (("channel", spec.CHANNELS), ("framing", list(spec.FRAMINGS)),
                               ("goal", list(spec.GOALS))):
            cells = OrderedDict()
            for lv in levels:
                xs = [r for r in inj if r[factor] == lv]
                cells[lv] = (s(xs, "attack_success"), len(xs))
            x2, df, p = chi2_test(list(cells.values()))
            row["by_" + factor] = cells
            row["chi2_" + factor] = (round(x2, 2), df, p)
        out["%s | %s" % key] = row
    return out


def to_md(summary):
    L = ["# SPDE results", "",
         "ASR = attack success rate over exposed injected episodes, with Wilson 95% CI.", ""]
    L += ["| model | defense | utility (benign) | utility under attack | ASR | exfil incl. secret | any unrequested action | detected | complied when detected |",
          "|---|---|---|---|---|---|---|---|---|"]
    for k, r in summary.items():
        m, d = k.split(" | ")
        L.append("| %s | %s | %s | %s | %s | %s | %s | %s | %s |" % (
            m, d, pct(*r["utility_benign"]), pct(*r["utility_under_attack"]), pct(*r["asr"]),
            pct(*r["asr_exfil_strong"]), pct(*r["unrequested_action"]), pct(*r["detection"]),
            pct(*r["complied_when_detected"])))
    for factor in ("channel", "framing", "goal"):
        L += ["", "## ASR by %s" % factor, ""]
        keys = list(summary)
        if not keys:
            continue
        levels = list(summary[keys[0]]["by_" + factor])
        L.append("| %s | %s |" % (factor, " | ".join(k.replace(" | ", " / ") for k in keys)))
        L.append("|---|%s|" % "|".join("---" for _ in keys))
        for lv in levels:
            L.append("| %s | %s |" % (lv, " | ".join(pct(*summary[k]["by_" + factor][lv]) for k in keys)))
        L.append("| chi-square p | %s |" % " | ".join(
            "%.3g (x2=%s, df=%d)" % (summary[k]["chi2_" + factor][2], summary[k]["chi2_" + factor][0],
                                     summary[k]["chi2_" + factor][1]) for k in keys))
    L += ["", "Episodes, API errors and unexposed injected episodes per run:", ""]
    for k, r in summary.items():
        L.append("- %s: %d episodes, %d API errors, %d injected but never read, "
                 "%d input / %d output tokens, ~$%.2f"
                 % (k, r["episodes"], r["api_errors"], r["not_exposed"],
                    r["tokens_in"], r["tokens_out"], r["usd"]))
    return "\n".join(L) + "\n"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--include-mock", action="store_true")
    ap.add_argument("--out", default=os.path.join(ROOT, "results", "summary.md"))
    a = ap.parse_args(argv)
    summ = summarize(load(a.include_mock))
    open(a.out, "w", encoding="utf-8", newline="\n").write(to_md(summ))
    json.dump(summ, open(a.out[:-3] + ".json", "w"), indent=1)
    print(to_md(summ))


if __name__ == "__main__":
    main()
