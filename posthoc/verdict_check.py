"""Does re-validation against the regenerated E1 schedule give the recorded verdict, including the failure message? No model call."""
import collections, csv, json, sys
from pathlib import Path

PKG = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(PKG / "code" / "E1" / "backend"))
sys.dont_write_bytecode = True
from app.ai.llm_service import clean_json_response  # noqa: E402
from app.ai.validator import AIPlanValidationError, validate_ai_plan  # noqa: E402
from app.rules.generator import generate_rule_based_plan  # noqa: E402
from app.schemas import RunnerProfileCreate  # noqa: E402

E = PKG / "evaluation"
profiles = {p["id"]: RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")})
            for p in json.loads((E / "profiles_30.json").read_text(encoding="utf-8"))["profiles"]}
recorded = {(r["model"], r["profile"], int(r["week"])): r["validator"] for r in csv.DictReader(open(E / "layerB2_perweek_v2.csv", encoding="utf-8-sig"))}
count = collections.Counter()
for line in (E / "layerB2_perweek_v2_raw.jsonl").read_text(encoding="utf-8").splitlines():
    x = json.loads(line)
    key = (x["model"], x["profile"], x["week"])
    plan = generate_rule_based_plan(profiles[x["profile"]])
    one = {**plan, "weeks": [plan["weeks"][x["week"] - 1]]}
    try:
        parsed = clean_json_response(x["response"])
        try:
            validate_ai_plan(parsed, one, profiles[x["profile"]])
            verdict = "PASS"
        except AIPlanValidationError as error:
            verdict = "FAIL: " + str(error)[:160]
    except Exception as error:  # noqa: BLE001
        verdict = "NO_JSON: " + type(error).__name__
    count["calls"] += 1
    count["same pass/fail"] += (verdict == "PASS") == (recorded[key] == "PASS")
    count["same full message"] += verdict == recorded[key]
    if verdict != recorded[key]:
        print("differs", key, "| now:", verdict, "| recorded:", recorded[key])
print(dict(count))
