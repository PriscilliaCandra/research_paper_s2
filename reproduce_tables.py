"""Recompute the numbers printed in the manuscript from the stored artefacts and compare them with the printed values.
No model calls and no files written. Run from the package root: python reproduce_tables.py"""
import collections as C
import csv
import json
import os
import re
import statistics as S
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
E = ROOT / "evaluation"
ZONES = ("easy_fast", "easy_slow", "marathon", "threshold", "interval", "repetition")
checks = []


def check(item, printed, computed):
    checks.append(printed == computed)
    print(f"{'MATCH   ' if printed == computed else 'MISMATCH'} {item}: printed {printed} | computed {computed}")


def rows(name):
    return list(csv.DictReader(open(E / name, encoding="utf-8-sig")))


def sec(text):
    m, s = text.strip().split(":")
    return int(m) * 60 + int(s)


def child(version, code):
    env = {**os.environ, "PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0"}
    out = subprocess.run([sys.executable, "-c", code, str(E)], cwd=ROOT / "code" / version / "backend", env=env,
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


PLANS = """
import json, sys
from app.schemas import RunnerProfileCreate
from app.rules.generator import generate_rule_based_plan
P = json.load(open(sys.argv[1] + "/profiles_30.json", encoding="utf-8"))["profiles"]
print(json.dumps({p["id"]: [p, generate_rule_based_plan(RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")}))["weeks"]] for p in P}))
"""
E1, E2 = child("E1", PLANS), child("E2", PLANS)

print("== Profiles and week counts")
km = [p["current_weekly_mileage"] for p, _ in E1.values()]
days = [p["training_days_per_week"] for p, _ in E1.values()]
check("profiles, km range, day range", (30, 11.0, 82.9, 3, 6), (len(E1), min(km), max(km), min(days), max(days)))
phase = C.Counter()
for _, weeks in E1.values():
    for i, w in enumerate(weeks):
        phase["first" if i == 0 else "build" if "Progressive" in w["phase"] else "cutback" if "Cutback" in w["phase"] else "taper"] += 1
check("weeks total, build, cutback, taper, first", (328, 186, 52, 60, 30),
      (sum(phase.values()), phase["build"], phase["cutback"], phase["taper"], phase["first"]))

print("== IV-A: re-implementation and calculator")
a = rows("layerA_engine_vs_reference.csv")
v = [abs(float(x[f"err_{z}_s"])) for x in a for z in ZONES]
check("re-impl: VDOT max, n, median, max", (0.005, 180, 0.25, 0.53),
      (max(float(x["vdot_abs_err"]) for x in a), len(v), round(S.median(v), 2), max(v)))
man = rows("calculator_values_manual_entry.csv")
check("calculator VDOT max difference", 0.05, round(max(abs(float(x["engine_vdot"]) - float(x["official_vdot"])) for x in man), 2))
diff = {x["id"]: {z: sec(x[f"engine_{z}"]) - sec(x[f"official_{z}"]) for z in ZONES} for x in man}
stored = {x["id"]: {z: int(float(x[f"diff_{z}_s"])) for z in ZONES} for x in rows("layerC_vdot_comparison_results.csv")}
check("stored difference file equals manual entry", True, diff == stored)
al = [abs(d[z]) for d in diff.values() for z in ZONES]
check("all: n, median, mean, max, within 10", (180, 6.0, 10.9, 52, 103),
      (len(al), S.median(al), round(S.mean(al), 1), max(al), sum(i <= 10 for i in al)))
check("profiles with all six within 10", 4, sum(all(abs(d[z]) <= 10 for z in ZONES) for d in diff.values()))
printed = {"easy_fast": (14, 44, 7), "easy_slow": (13, 52, 6), "marathon": (3, 6, 30), "threshold": (2, 30, 21),
           "interval": (2.5, 50, 19), "repetition": (3, 43, 20)}
for z in ZONES:
    d = [abs(x[z]) for x in diff.values()]
    check(f"Table IV calculator {z}: median, max, <=10", printed[z], (S.median(d), max(d), sum(i <= 10 for i in d)))
low = [x["id"] for x in man if float(x["engine_vdot"]) < 32]
means = {z: S.mean(diff[i][z] for i in low) for z in ZONES}
others = [means[z] for z in ZONES if z != "marathon"]
check("VDOT<32: profiles, slower range excl. marathon, marathon", (10, 19, 32, 3),
      (len(low), round(min(others)), round(max(others)), round(means["marathon"])))
check("profiles below 30 among those below 32", 8, sum(float(x["engine_vdot"]) < 30 for x in man))

print("== IV-A: book tables")
sheet = rows("book_crosscheck_manual_entry.csv")
vd = [abs(float(re.search(r"difference ([+-][\d.]+)", x["book_value_or_page_ref_FILL_BY_OWNER"]).group(1)))
      for x in sheet if x["section"] == "5K time to VDOT" and "difference" in x["book_value_or_page_ref_FILL_BY_OWNER"]]
check("book VDOT: n, max difference", (8, 0.07), (len(vd), max(vd)))
book = C.defaultdict(list)
for x in sheet:
    note = x["book_value_or_page_ref_FILL_BY_OWNER"]
    if x["section"] != "zone paces per km" or not note.startswith("Table 5.2"):
        continue
    fast, slow = re.search(r"E (\d+:\d+)-(\d+:\d+)", note).groups()
    ref = {"easy_fast": sec(fast), "easy_slow": sec(slow), "marathon": sec(re.search(r"M (\d+:\d+)", note).group(1)),
           "threshold": sec(re.search(r"T (\d+:\d+)", note).group(1))}
    i400 = re.search(r"I I 400 m (\d+:\d+)", note)
    ref["interval"] = sec(i400.group(1)) * 2.5 if i400 else sec(re.search(r"; I (\d+:\d+)", note).group(1))
    dist, value = re.search(r"R (200|400) m (\d+:\d+|\d+ s)", note).groups()
    split = sec(value) if ":" in value else int(value.split()[0])
    ref["repetition"] = split * (1000 / int(dist))
    easy = [sec(t) for t in re.findall(r"\d+:\d+", x["engine_easy"])]
    eng = {"easy_fast": easy[0], "easy_slow": easy[1],
           **{z: sec(x[f"engine_{z}"].split()[0]) for z in ("marathon", "threshold", "interval", "repetition")}}
    for z in ZONES:
        book[z].append(abs(eng[z] - ref[z]))
every = [d for z in ZONES for d in book[z]]
check("book paces: n, median, max", (42, 2.8, 9), (len(every), round(S.median(every), 1), round(max(every))))
printed = {"easy_fast": (4.0, 7), "easy_slow": (8.4, 9), "marathon": (4.6, 9), "threshold": (0.0, 0),
           "interval": (1.2, 2), "repetition": (3.4, 6)}
for z in ZONES:
    check(f"Table IV book {z}: mean, max", printed[z], (round(S.mean(book[z]), 1), round(max(book[z]))))

print("== Table V and revision costs")


def compliance(plans):
    n, hit, longest = C.Counter(), C.defaultdict(set), 0
    for pid, (p, weeks) in plans.items():
        base, tot = p["current_weekly_mileage"], [w["weekly_mileage_km"] for w in weeks]
        for i, w in enumerate(weeks):
            mx = max(x["distance_km"] for x in w["workouts"])
            longest = max(longest, mx)
            if mx > 0.5 * tot[i]:
                n["half"] += 1
                hit["half"].add(pid)
            if "Progressive" in w["phase"] and i:
                n["build"] += tot[i] / tot[i - 1] - 1 > 0.103
            if "Cutback" in w["phase"] and abs(tot[i] / tot[i - 1] - 0.85) > 0.03:
                n["cut"] += 1
                hit["cut"].add(pid)
        n["week1"] += tot[0] > 1.08 * base + 0.15
        n["taper"] += abs(tot[-2] / base - 0.85) > 0.05 or abs(tot[-1] / base - 0.55) > 0.05
    return (n["build"], n["cut"], len(hit["cut"]), n["taper"], n["half"], n["week1"], longest), len(hit["half"])


check("Table V E1 (build, cutback wk, cutback prof, taper, half, week1, longest)", (0, 3, 3, 7, 27, 3, 52.4), compliance(E1)[0])
check("Table V E2", (0, 6, 4, 4, 0, 0, 21.0), compliance(E2)[0])
def sensitivity(plans):
    build, cut = [], []
    for _, weeks in plans.values():
        tot = [w["weekly_mileage_km"] for w in weeks]
        for i, w in enumerate(weeks):
            if "Progressive" in w["phase"] and i:
                build.append(tot[i] / tot[i - 1] - 1)
            if "Cutback" in w["phase"]:
                cut.append(abs(tot[i] / tot[i - 1] - 0.85))
    return build, cut


(b1, k1), (b2, k2) = sensitivity(E1), sensitivity(E2)
check("IV-A: build weeks above 10.0% and above 10.3%, E1 and E2", (0, 0, 0, 0),
      tuple(sum(x > limit for x in b) for b in (b1, b2) for limit in (0.10, 0.103)))
check("IV-A: largest build-week increase in percent, E1 and E2", 9.56, round(100 * max(b1 + b2), 2))
check("IV-A: cutback weeks off at half tolerance (0.015), E1, E2, of", (3, 8, 52),
      (sum(x > 0.015 for x in k1), sum(x > 0.015 for x in k2), len(k2)))
check("profiles holding the 27 oversized sessions", 5, compliance(E1)[1])
peak = lambda plans, i: max(w["weekly_mileage_km"] for w in plans[i][1])
drop = [100 * (peak(E2, i) / peak(E1, i) - 1) for i in E1]
check("peak down >5%: profiles, largest", (9, 52), (sum(d < -5 for d in drop), round(-min(drop))))
check("lowest E2 first-week ratio", 0.58, round(min(w[0]["weekly_mileage_km"] / p["current_weekly_mileage"] for p, w in E2.values()), 2))
below = [(peak(E2, i), E2[i][0]["current_weekly_mileage"]) for i in E2 if peak(E2, i) < E2[i][0]["current_weekly_mileage"]]
check("E2 peak below current volume: profiles, example present", (5, True), (len(below), (48.0, 82.9) in below))
hm = [w for p, w in E2.values() if p["target_race_distance"] == "Half Marathon" and p["experience_level"] == "Beginner"]
pk = [max(x["weekly_mileage_km"] for x in w) for w in hm]
lg = [max(x["distance_km"] for y in w for x in y["workouts"]) for w in hm]
check("half-marathon beginner E2: peak range, longest range", (14.1, 27.3, 4.2, 8.2), (min(pk), max(pk), min(lg), max(lg)))
hg = next(x for x in rows("higdon_structure_manual_entry.csv") if x["target_race_distance"] == "Half Marathon" and x["experience_level"] == "Beginner")
check("Higdon reference peak and long run", (32.3, 16.1), (float(hg["higdon_peak_weekly_km"]), float(hg["higdon_peak_long_run_km"])))

print("== LLM pace estimation (supplementary)")
r = rows("layerA_llm_qwen2.5_3b.csv")
e = [abs(float(x[f"err_{z}_s"])) for x in r for z in ZONES if x[f"err_{z}_s"]]
official = {x["id"]: {z: sec(x[f"official_{z}"]) for z in ZONES} for x in man}
f = [abs(float(x[f"llm_{z}"]) - official[x["id"]][z]) for x in r for z in ZONES if x[f"llm_{z}"]]
check("pace estimation: calls, values, median vs re-impl, vs calculator", (90, 540, 88.9, 88.0), (len(r), len(e), round(S.median(e), 1), round(S.median(f), 1)))

print("== RQ2: Tables III and VI, whole-plan weeks")
runs = {"whole": rows("layerB2_replication.csv") + rows("layerB2_replication_large.csv"),
        "v1": rows("layerB2_perweek.csv"), "v2": rows("layerB2_perweek_v2.csv")}
check("calls and passes: whole, v1, v2", [(20, 1), (80, 6), (80, 19)],
      [(len(x), sum(i["validator"] == "PASS" for i in x)) for x in runs.values()])


def category(text):
    for key, label in (("PASS", "pass"), ("week count", "WC"), ("workout count", "EC"), ("week number", "WN"), ("week_number", "WN"), ("NO_JSON", "NJ")):
        if key in text:
            return label
    return "OT"


names = {"qwen2.5:3b": "qwen 3B", "llama3.2:3b": "llama 3B", "qwen2.5:7b": "qwen 7B", "llama3.1:8b": "llama 8B"}
printed = {("whole", "qwen 3B"): (0, 3, 2, 0, 0, 0), ("whole", "llama 3B"): (1, 2, 1, 0, 0, 1), ("whole", "qwen 7B"): (0, 2, 3, 0, 0, 0),
           ("whole", "llama 8B"): (0, 1, 4, 0, 0, 0), ("v1", "qwen 3B"): (2, 0, 10, 26, 2, 0), ("v1", "llama 3B"): (4, 9, 1, 22, 3, 1),
           ("v2", "qwen 3B"): (4, 1, 33, 0, 2, 0), ("v2", "llama 3B"): (15, 15, 5, 1, 4, 0)}
for (run, model), want in printed.items():
    c = C.Counter(category(i["validator"]) for i in runs[run] if names[i["model"]] == model)
    check(f"Table VI {run} {model}", want, tuple(c[k] for k in ("pass", "WC", "EC", "WN", "NJ", "OT")))
want = {"qwen 3B": 19, "llama 3B": 26, "qwen 7B": 26, "llama 8B": 33}
for model, n in want.items():
    check(f"whole-plan week objects {model}", n, sum(int(i["weeks_in_output"]) for i in runs["whole"] if names[i["model"]] == model))
check("llama calls cut at the output limit: v1, v2", (3, 4),
      tuple(sum(i["done_reason"] == "length" and i["model"] == "llama3.2:3b" for i in runs[k]) for k in ("v1", "v2")))
for run in ("v1", "v2"):
    perfect = C.Counter((i["model"], i["profile"]) for i in runs[run] if i["validator"] == "PASS")
    check(f"any profile with all eight weeks accepted, one-week calls {run}", False, any(n == 8 for n in perfect.values()))
whole = [(i["model"], i["profile"], i["weeks_in_output"]) for i in runs["whole"] if i["validator"] == "PASS"]
check("the only accepted complete plan is one whole-plan call", [("llama3.2:3b", "P02", "8")], whole)
check("regression test selections and seeds", (8, 6), (len(re.findall(r'\n    \["', (ROOT / "code/E3/backend/tests/test_rule_engine_determinism.py").read_text(encoding="utf-8"))),
      1 + len(re.findall(r'"\d"', re.search(r"for seed in \(([^)]*)\)", (ROOT / "code/E3/backend/tests/test_rule_engine_determinism.py").read_text(encoding="utf-8")).group(1)))))

print("== Table VII and entry counts")


def same(w, b):
    try:
        dist = abs(float(w.get("distance_km")) - b["distance_km"]) <= 0.05
    except (TypeError, ValueError):
        dist = False
    return dist and all(str(w.get(k)).strip() == b[k].strip() for k in ("workout_type", "pace_target", "intensity_zone"))


verdict = {(x["model"], x["profile"], int(x["week"])): x["validator"] for x in runs["v2"]}
raw = [json.loads(line) for line in open(E / "layerB2_perweek_v2_raw.jsonl", encoding="utf-8")]
t, parsed, deviating_calls, cover, full = C.defaultdict(C.Counter), {}, set(), C.defaultdict(set), C.defaultdict(set)
for x in raw:
    key, m = (x["model"], x["profile"], x["week"]), names[x["model"]]
    try:
        out = json.loads(re.sub(r"^```(?:json)?|```$", "", x["response"].strip()).strip())
    except ValueError:
        continue
    parsed[key] = out
    t[m]["parseable"] += 1
    ref = E1[x["profile"]][1][x["week"] - 1]
    req = {w["day"]: w for w in ref["workouts"]}
    alt = {w["day"]: w for w in E2[x["profile"]][1][x["week"] - 1]["workouts"]}
    right = set()
    for i, week in enumerate(out.get("weeks") or []):
        for w in week.get("workouts") or []:
            b = req.get(w.get("day"))
            ok = b is not None and same(w, b)
            kind = "first" if i == 0 else "extra"
            t[m][kind] += 1
            t[m][kind + "_ok"] += ok
            if ok:
                right.add(w["day"])
                if i == 0:
                    cover[(x["profile"], x["week"])].add(w["day"])
            if i and not ok:
                deviating_calls.add(key)
            if i == 0:
                t["all"]["rest" if b and b["workout_type"] == "Rest & Recovery" else "session"] += ok
                t["all"]["pass_entries" if verdict[key] == "PASS" else "reject_entries"] += ok
                t["all"]["e2"] += w.get("day") in alt and same(w, alt[w.get("day")])
        if i == 0 and week.get("weekly_mileage_km") is not None:
            t["all"]["mileage"] += 1
            t["all"]["mileage_ok"] += abs(float(week["weekly_mileage_km"]) - ref["weekly_mileage_km"]) <= 0.15
    t[m]["any"] += len(right)
for m, want in (("qwen 3B", (62, 266, 62, 68, 68, 6, 0, 68)), ("llama 3B", (132, 252, 132, 218, 194, 86, 24, 166))):
    c = t[m]
    check(f"Table VII {m} (first, parseable denom, first ok, all, all ok, extra, extra deviating, any)", want,
          (c["first"], 7 * c["parseable"], c["first_ok"], c["first"] + c["extra"], c["first_ok"] + c["extra_ok"],
           c["extra"], c["extra"] - c["extra_ok"], c["any"]))
a = t["all"]
check("first-object: rest, sessions, from passing, from rejected", (87, 107, 133, 61), (a["rest"], a["session"], a["pass_entries"], a["reject_entries"]))
check("first-week mileages matching / present", (74, 74), (a["mileage_ok"], a["mileage"]))
check("llama calls with deviating extra entries", 8, len(deviating_calls))
check("first-object entries matching E2", 145, a["e2"])
check("profile-weeks supported, with all seven days", (40, 18), (len(cover), sum(len(d) == 7 for d in cover.values())))

print("== Table VIII quotes")
quotes = [("llama3.2:3b", "P13", 4, "Monday", "Take a gentle 5K easy run at 06:45/km pace"), ("llama3.2:3b", "P13", 4, "Monday", "As you walk"),
          ("llama3.2:3b", "P13", 4, "Tuesday", "during a 10K easy run at 06:41/km"), ("llama3.2:3b", "P07", 5, "Monday", "move into a 5-minute easy jog"),
          ("llama3.2:3b", "P07", 5, "Monday", "ease into a 10-minute easy run at a conversational pace"),
          ("qwen2.5:3b", "P07", 2, "Monday", "start with 15 minutes of light jogging"),
          ("qwen2.5:3b", "P07", 2, "Wednesday", "start with 10 minutes of easy jogging"), ("qwen2.5:3b", "P07", 2, "Wednesday", "Take this day off"),
          ("qwen2.5:3b", "P07", 2, "Friday", "start with 10 minutes of easy jogging"), ("qwen2.5:3b", "P07", 2, "Friday", "Take this day off")]
found = 0
for m, p, w, day, q in quotes:
    entry = next(i for i in parsed[(m, p, w)]["weeks"][0]["workouts"] if i["day"] == day)
    found += verdict[(m, p, w)] == "PASS" and entry["workout_type"] == "Rest & Recovery" and any(q in str(val) for val in entry.values())
check("quotes found in passing outputs on rest entries", len(quotes), found)

print(f"\n{sum(checks)} of {len(checks)} checks match")
sys.exit(0 if all(checks) else 1)
