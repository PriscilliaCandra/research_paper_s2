"""Recount the RQ1 and RQ2 metrics from stored artefacts and re-run the reported determinism checks.
No model calls, no new data; writes nothing.
Usage: python metrik_rq.py"""
import collections as C
import csv
import itertools
import json
import os
import statistics as S
import subprocess
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
E = os.path.join(ROOT, "evaluation")
OLD, PRE, NEW = (os.path.join(ROOT, "code", v, "backend") for v in ("E1", "E2", "E3"))
PROFILES = os.path.join(E, "profiles_30.json")
ZONES = ("easy_fast", "easy_slow", "marathon", "threshold", "interval", "repetition")


def rows(name):
    return list(csv.DictReader(open(os.path.join(E, name), encoding="utf-8-sig")))


def run(backend, code, seed="0"):
    env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1"}
    out = subprocess.run([sys.executable, "-c", code], cwd=backend, env=env, capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


PLANS = f"""
import json
from app.schemas import RunnerProfileCreate
from app.rules.generator import generate_rule_based_plan
P = json.load(open(r"{PROFILES}", encoding="utf-8"))["profiles"]
out = {{p["id"]: [p["current_weekly_mileage"], generate_rule_based_plan(RunnerProfileCreate(
    **{{k: v for k, v in p.items() if k not in ("id", "synthetic")}}))["weeks"]] for p in P}}
print(json.dumps(out))
"""

COMBOS = """
import json, itertools
from app.rules.generator import generate_rule_based_plan
from tests.factories import make_profile
D = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
out = {}
for n in range(1, 8):
    for days in itertools.combinations(D, n):
        p = make_profile(training_days_per_week=n, preferred_training_days=list(days))
        out["+".join(days)] = generate_rule_based_plan(p)["weeks"]
print(json.dumps(out))
"""

print("== A. re-implementation (30 profiles)")
r = rows("layerA_engine_vs_reference.csv")
print("vdot max", max(float(x["vdot_abs_err"]) for x in r))
v = [abs(float(x[f"err_{z}_s"])) for x in r for z in ZONES]
print("pace n", len(v), "median", round(S.median(v), 3), "mean", round(S.mean(v), 3), "max", max(v))

print("== B. calculator (30 profiles)")
c = rows("layerC_vdot_comparison_results.csv")
for z in ZONES:
    d = [float(x[f"diff_{z}_s"]) for x in c]
    a = [abs(i) for i in d]
    print(z, "median", S.median(a), "mean", round(S.mean(a), 1), "max", max(a), "<=10", sum(i <= 10 for i in a),
          "<=5", sum(i <= 5 for i in a), "range", min(d), max(d))
a = [abs(float(x[f"diff_{z}_s"])) for x in c for z in ZONES]
print("all n", len(a), "median", S.median(a), "mean", round(S.mean(a), 1), "max", max(a), "<=10", sum(i <= 10 for i in a))
print("profiles with all six <=10:", sum(all(abs(float(x[f"diff_{z}_s"])) <= 10 for z in ZONES) for x in c))

print("== C. compliance, before (E1) and after (E2) the allocation revision")
res = {}
for name, backend in (("before", OLD), ("after", PRE)):
    plans = run(backend, PLANS)
    res[name] = plans
    n = C.Counter()
    hit = C.defaultdict(set)
    longest = 0
    for pid, (base, weeks) in plans.items():
        tot = [w["weekly_mileage_km"] for w in weeks]
        for i, w in enumerate(weeks):
            n["weeks"] += 1
            mx = max(x["distance_km"] for x in w["workouts"])
            longest = max(longest, mx)
            if mx > 0.5 * tot[i]:
                n["session_over_half"] += 1
                hit["session"].add(pid)
            if "Progressive" in w["phase"] and i:
                n["build_weeks"] += 1
                n["build_over"] += tot[i] / tot[i - 1] - 1 > 0.103
            if "Cutback" in w["phase"]:
                n["cutback_weeks"] += 1
                if abs(tot[i] / tot[i - 1] - 0.85) > 0.03:
                    n["cutback_off"] += 1
                    hit["cutback"].add(pid)
        n["week1_over"] += tot[0] > 1.08 * base + 0.15
        n["taper_off"] += abs(tot[-2] / base - 0.85) > 0.05 or abs(tot[-1] / base - 0.55) > 0.05
    print(name, dict(n), "profiles", {k: len(v) for k, v in hit.items()}, "longest session", longest,
          "min week1 ratio", round(min(w[0]["weekly_mileage_km"] / b for b, w in plans.values()), 2))
change = [100 * (max(w["weekly_mileage_km"] for w in res["after"][p][1]) / max(w["weekly_mileage_km"] for w in res["before"][p][1]) - 1)
          for p in res["before"]]
print("peak volume down >5%:", sum(i < -5 for i in change), "largest drop", round(min(change)))

print("== D. determinism")
for name, backend in (("before fix", PRE), ("after fix", NEW)):
    runs = [run(backend, COMBOS, str(s)) for s in range(12)]
    varying = [k for k in runs[0] if any(x[k] != runs[0][k] for x in runs[1:])]
    print(name, "day selections", len(runs[0]), "seeds 0-11, selections with differing plans:", len(varying))
profiles = [run(b, PLANS, s) for b in (PRE, NEW) for s in ("0", "7")]
print("30 profiles identical across seeds 0 and 7, before and after fix:", all(p == profiles[0] for p in profiles))

print("== RQ2. validation pass and whole-plan weeks returned")
for f in ("layerB2_replication.csv", "layerB2_replication_large.csv", "layerB2_perweek.csv", "layerB2_perweek_v2.csv"):
    x = rows(f)
    for m in dict.fromkeys(i["model"] for i in x):
        y = [i for i in x if i["model"] == m]
        extra = f"weeks returned {sum(int(i['weeks_in_output']) for i in y)}/{8 * len(y)}" if "weeks_in_output" in y[0] else ""
        print(f, m, "pass", sum(i["validator"].startswith("PASS") for i in y), "/", len(y), extra)
