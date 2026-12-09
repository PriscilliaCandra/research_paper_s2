"""Controlled mutation test of the validator (RQ3). No model call.
Rebuilds the 152 mutated copies from the stored v2 outputs, applies the unchanged E1 validator, and compares
each case and verdict with the recorded file. Writes nothing."""
import copy, json, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
EVAL = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(EVAL, "..", "code", "E1", "backend"))
sys.dont_write_bytecode = True
from app.ai.llm_service import clean_json_response  # noqa: E402
from app.ai.validator import validate_ai_plan  # noqa: E402
from app.rules.generator import generate_rule_based_plan  # noqa: E402
from app.schemas import RunnerProfileCreate  # noqa: E402

TEXT_FIELDS = ("warmup_cooldown", "workout_execution", "recovery_instruction", "purpose")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def accepts(output, reference, profile):
    try:
        validate_ai_plan(copy.deepcopy(output), reference, profile)
        return True
    except Exception:  # noqa: BLE001
        return False


profiles = {p["id"]: RunnerProfileCreate(**{k: v for k, v in p.items() if k not in ("id", "synthetic")})
            for p in load(os.path.join(EVAL, "profiles_30.json"))["profiles"]}
bases = []
with open(os.path.join(EVAL, "layerB2_perweek_v2_raw.jsonl"), encoding="utf-8") as f:
    for line in f:
        x = json.loads(line)
        plan = generate_rule_based_plan(profiles[x["profile"]])
        reference = {**plan, "weeks": [plan["weeks"][x["week"] - 1]]}
        try:
            output = clean_json_response(x["response"])
        except Exception:  # unparseable output
            continue
        if accepts(output, reference, profiles[x["profile"]]):
            bases.append(((x["model"], x["profile"], x["week"]), output, reference))
bases.sort(key=lambda b: b[0])

spec = load(os.path.join(HERE, "mutation_spec.json"))
kinds = [(kind, name, sentences) for kind in ("contradiction", "consistent_control") for name, sentences in spec[kind].items()]
cases = []
for b, ((model, pid, week), output, reference) in enumerate(bases):
    rest = [w["day"] for w in reference["weeks"][0]["workouts"] if w["workout_type"] == "Rest & Recovery"]
    for c, (kind, name, sentences) in enumerate(kinds):
        day, sentence = rest[c % len(rest)], sentences[b % len(sentences)]
        mutated = copy.deepcopy(output)
        entry = next(w for w in mutated["weeks"][0]["workouts"] if w["day"] == day)
        entry.update({f: "" for f in TEXT_FIELDS} | {"workout_execution": sentence})
        cases.append((model, pid, week, day, name, sentence, "ACCEPT" if accepts(mutated, reference, profiles[pid]) else "REJECT"))

recorded = [(c["source_model"], c["source_profile_id"], c["source_week_number"], c["day"], c["mutation_type"],
             c["mutated_narrative"]["workout_execution"], c["validator_result"])
            for c in load(os.path.join(HERE, "mutation_cases.json"))["cases"]]
contradicting = [c for c in cases if c[4] in spec["contradiction"]]
controls = [c for c in cases if c[4] in spec["consistent_control"]]
print("passing outputs:", len(bases))
print("contradicting copies accepted:", sum(c[6] == "ACCEPT" for c in contradicting), "of", len(contradicting))
print("control copies accepted:", sum(c[6] == "ACCEPT" for c in controls), "of", len(controls))
print("identical to the recorded cases:", cases == recorded)
