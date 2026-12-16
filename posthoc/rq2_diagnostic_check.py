"""Recount the RQ2 diagnostic figures of Section IV-B (camera-ready) from the stored files. No model calls.

Checks:
  1. week-number first failures per prompt and model, and which week number those calls returned;
  2. how first-failure categories moved between prompt A and prompt B (Table V);
  3. for prompt B, the week objects beyond the first one: their week_number labels and their entries,
     and how many entries differ from the requested week (Table VI, "Deviating among extra entries").
Usage: python posthoc/rq2_diagnostic_check.py   (from the package root)
"""
import collections
import csv
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "code", "E1", "backend"))
from app.ai.llm_service import clean_json_response  # noqa: E402
from app.rules.generator import generate_rule_based_plan  # noqa: E402
from app.schemas import RunnerProfileCreate  # noqa: E402

D = os.path.join(ROOT, "evaluation")
RUNS = {"prompt A": "layerB2_perweek.csv", "prompt B": "layerB2_perweek_v2.csv"}


def category(message):
    if message.startswith("PASS"):
        return "Pass"
    if message.startswith("NO_JSON"):
        return "NJ"
    if "week count mismatch" in message:
        return "WC"
    if "workout count mismatch" in message:
        return "EC"
    if "week_number mismatch" in message:
        return "WN"
    return "OT"


print("== 1-2. first-failure categories and week numbers returned on week-number failures")
for run, name in RUNS.items():
    rows = list(csv.DictReader(open(os.path.join(D, name), encoding="utf-8-sig")))
    by_model = collections.defaultdict(collections.Counter)
    returned = collections.Counter()
    for r in rows:
        c = category(r["validator"])
        by_model[r["model"]][c] += 1
        if c == "WN":
            returned[re.search(r"got (\d+)", r["validator"]).group(1)] += 1
    for model, c in by_model.items():
        print(f"{run:9s} {model:12s}", {k: c.get(k, 0) for k in ("Pass", "WC", "EC", "WN", "NJ", "OT")})
    print(f"{run:9s} week-number failures: {sum(returned.values())}/{len(rows)}; week number returned: {dict(returned)}")

print("== 3. prompt B: week objects beyond the first one")
profiles = json.load(open(os.path.join(D, "profiles_30.json"), encoding="utf-8"))["profiles"]
plans = {p["id"]: generate_rule_based_plan(RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")}))
         for p in profiles}


def same(w, b):
    try:
        dist = abs(float(w.get("distance_km")) - b["distance_km"]) <= 0.05
    except (TypeError, ValueError):
        dist = False
    return dist and all(str(w.get(k)).strip() == b[k].strip() for k in ("workout_type", "pace_target", "intensity_zone"))


count = collections.defaultdict(collections.Counter)
for line in open(os.path.join(D, "layerB2_perweek_v2_raw.jsonl"), encoding="utf-8"):
    x = json.loads(line)
    try:
        out = clean_json_response(x["response"])
    except Exception:  # unparseable output
        continue
    requested = {w["day"]: w for w in plans[x["profile"]]["weeks"][x["week"] - 1]["workouts"]}
    weeks = out.get("weeks") or []
    c = count[x["model"]]
    for i, week in enumerate(weeks):
        entries = week.get("workouts") or []
        matching = sum(1 for w in entries if requested.get(w.get("day")) is not None and same(w, requested[w.get("day")]))
        c["entries"] += len(entries)
        if i == 0:
            c["first_entries"] += len(entries)
            c["first_deviating"] += len(entries) - matching
            continue
        label = "other_week" if week.get("week_number") != x["week"] else "requested_week"
        c[f"extra_objects_{label}"] += 1
        c[f"extra_entries_{label}"] += len(entries)
        c["extra_deviating"] += len(entries) - matching
    if len(weeks) > 1:
        c["calls_with_extra_objects"] += 1
for model, c in count.items():
    print(model, dict(c))
