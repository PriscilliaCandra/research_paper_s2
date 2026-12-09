"""How well is the reconstructed (not stored) v2 reference schedule supported? No model call.
(1) E1 under 12 hash seeds for the five profiles; (2) entries returned by the models, which saw only the original
prompt, compared with the E1 and the E2 reconstructions; (3) profile-weeks that have such support."""
import json, os, subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "evaluation"
IDS = ["P02", "P07", "P09", "P12", "P13"]
BUILD = r"""
import json, sys
sys.path.insert(0, sys.argv[1]); sys.dont_write_bytecode = True
from app.rules.generator import generate_rule_based_plan
from app.schemas import RunnerProfileCreate
plans = {}
for p in json.load(open(sys.argv[2], encoding="utf-8"))["profiles"]:
    if p["id"] in sys.argv[3].split(","):
        plans[p["id"]] = generate_rule_based_plan(RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")}))["weeks"]
print(json.dumps(plans, sort_keys=True))
"""


def plans(backend, seed):
    run = subprocess.run([sys.executable, "-c", BUILD, str(backend), str(DATA / "profiles_30.json"), ",".join(IDS)],
                         capture_output=True, check=True, text=True, env={**os.environ, "PYTHONHASHSEED": str(seed)}, cwd=backend)
    return run.stdout


e1, e2 = ROOT / "code" / "E1" / "backend", ROOT / "code" / "E2" / "backend"
by_seed = [plans(e1, s) for s in range(12)]
print("E1 schedules of the five profiles identical across seeds 0-11:", len(set(by_seed)) == 1)
reference = {"E1": json.loads(by_seed[0]), "E2": json.loads(plans(e2, 0))}


def fields(w):
    try:
        return str(w["workout_type"]).strip(), round(float(w["distance_km"]), 1), str(w["pace_target"]).strip(), str(w["intensity_zone"]).strip()
    except (KeyError, TypeError, ValueError):
        return None


raw = [json.loads(x) for x in (DATA / "layerB2_perweek_v2_raw.jsonl").read_text(encoding="utf-8").splitlines()]
for name, ref in reference.items():
    total = match = rest = rest_match = 0
    supported, full = set(), set()
    for x in raw:
        text = x["response"].strip()
        text = text[7:] if text.startswith("```json") else text[3:] if text.startswith("```") else text
        text = text[:-3] if text.endswith("```") else text
        try:
            first = json.loads(text.strip())["weeks"][0]["workouts"]
        except Exception:  # unparseable or no week object
            continue
        week = {w["day"]: w for w in ref[x["profile"]][x["week"] - 1]["workouts"]}
        good = set()
        for w in first:
            b = week.get(w.get("day"))
            ok = b is not None and fields(w) == fields(b)
            total += 1
            match += ok
            if b is not None and b["workout_type"] == "Rest & Recovery":
                rest += 1
                rest_match += ok
            if ok:
                good.add(w["day"])
        if good:
            supported.add((x["profile"], x["week"]))
        if len(good) == 7:
            full.add((x["profile"], x["week"]))
    print(f"{name}: returned first-week entries matching {match}/{total}; on its rest days {rest_match}/{rest}; "
          f"profile-weeks with any matching entry {len(supported)}/40, with all seven days matched {len(full)}/40")
differ = sum(reference["E1"][p][i]["workouts"] != reference["E2"][p][i]["workouts"] for p in IDS for i in range(8))
print("profile-weeks whose schedule differs between E1 and E2:", differ, "of 40")
