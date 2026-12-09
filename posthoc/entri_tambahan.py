"""Compare every week object in the stored one-week (v2) outputs with the requested week.
Usage: python entri_tambahan.py. No model calls."""
import collections, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

sys.path.insert(0, os.path.join(ROOT, "code", "E1", "backend"))
from app.ai.llm_service import clean_json_response  # noqa: E402
from app.rules.generator import generate_rule_based_plan  # noqa: E402
from app.schemas import RunnerProfileCreate  # noqa: E402

D = os.path.join(ROOT, "evaluation")
plans = {
    p["id"]: generate_rule_based_plan(RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")}))
    for p in json.load(open(os.path.join(D, "profiles_30.json"), encoding="utf-8"))["profiles"]
}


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
    correct_days = set()
    for i, week in enumerate(out.get("weeks") or []):
        where = "first" if i == 0 else "additional"
        for w in week.get("workouts") or []:
            b = requested.get(w.get("day"))
            ok = b is not None and same(w, b)
            count[x["model"]][where + "_entries"] += 1
            count[x["model"]][where + "_matching"] += ok
            if ok:
                correct_days.add(w["day"])
    count[x["model"]]["days_correct_any_object"] += len(correct_days)

for model, c in count.items():
    print(model, dict(c))
