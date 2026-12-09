"""Run every offline check from the package root. No model calls."""
import subprocess, sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
STEPS = [("reproduce_tables.py", ROOT), ("posthoc/verdict_check.py", ROOT), ("posthoc/reference_schedule_check.py", ROOT),
         ("posthoc/metrik_rq.py", ROOT), ("posthoc/entri_tambahan.py", ROOT), ("evaluation/mutation/mutation_test.py", ROOT)]
failed = []
for script, cwd in STEPS:
    print("=====", script, flush=True)
    if subprocess.run([sys.executable, "-B", str(ROOT / script)], cwd=cwd).returncode:
        failed.append(script)
print("===== regression test", flush=True)
if subprocess.run([sys.executable, "-B", "-m", "pytest", "-q", "-p", "no:cacheprovider", "tests/test_rule_engine_determinism.py"],
                  cwd=ROOT / "code" / "E3" / "backend").returncode:
    failed.append("pytest")
print("failed:", failed or "none")
sys.exit(1 if failed else 0)
