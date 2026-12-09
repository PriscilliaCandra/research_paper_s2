"""
Identical input must give an identical plan in every process. String-set
iteration order depends on PYTHONHASHSEED, so each seed needs its own
interpreter; checking within one process would not see a difference.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]

# Day choices without a Tuesday/Wednesday/Thursday candidate (or only the long
# run on one), where the quality day comes from the fallback branch.
SCRIPT = """
import json
from app.rules.generator import generate_rule_based_plan
from tests.factories import make_profile

out = {}
for days in (
    ["Monday", "Tuesday", "Friday"],
    ["Monday", "Wednesday", "Friday"],
    ["Monday", "Thursday", "Friday"],
    ["Monday", "Friday", "Saturday"],
    ["Monday", "Friday", "Sunday"],
    ["Monday", "Saturday", "Sunday"],
    ["Friday", "Saturday", "Sunday"],
    ["Monday", "Friday", "Saturday", "Sunday"],
):
    profile = make_profile(training_days_per_week=len(days), preferred_training_days=days)
    out["+".join(days)] = generate_rule_based_plan(profile)["weeks"]
print(json.dumps(out, sort_keys=True))
"""


def _plans(seed: str) -> dict:
    env = {**os.environ, "PYTHONHASHSEED": seed, "PYTHONDONTWRITEBYTECODE": "1"}
    result = subprocess.run(
        [sys.executable, "-c", SCRIPT], cwd=BACKEND, env=env,
        capture_output=True, text=True, check=True,
    )
    return json.loads(result.stdout)


def test_plan_does_not_depend_on_hash_seed():
    reference = _plans("0")
    for seed in ("1", "2", "3", "4", "5"):
        other = _plans(seed)
        differing = [days for days in reference if reference[days] != other[days]]
        assert not differing, f"PYTHONHASHSEED={seed} changed the plan for {differing}"
