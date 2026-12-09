# Artifact package (anonymized for double-blind review)

All runner profiles are synthetic.

## Contents

- `code/E1/`: engine before the session-allocation revision; used for compliance "before" and for the plan-return runs (RQ2, RQ3).
- `code/E2/`: with the allocation revision; compliance "after" and the hash-seed test before the fix.
- `code/E3/`: E2 plus the one-line quality-day fix, with its regression test `tests/test_rule_engine_determinism.py`.
- `evaluation/`: experiment scripts, the 30 synthetic profiles, recorded results, and manually entered reference values.
- `posthoc/`: scripts that recount reported metrics from stored files.
- `CONFIGURATION.md`: recorded settings, and what was not recorded.
- `MANIFEST.sha256`: file hashes.

## Paper results and files (all in `evaluation/`)

| Result | Code | Script | Recorded file |
|---|---|---|---|
| Agreement with re-implementation | same module in E1-E3 | `layer_a.py` | `layerA_engine_vs_reference.csv` |
| Agreement with VDOT Running Calculator (Table IV) | same | manual entry | `calculator_values_manual_entry.csv`, `layerC_vdot_comparison_results.csv` |
| Compliance before / after (Table V) | E1 / E2 | `layerB_engine_audit.py` / `_v2.py`, `../posthoc/metrik_rq.py` | `layerB_engine_audit*.csv`, `layerB_old_vs_revised_engine.csv` |
| Higdon context | E1 / E2 | `layerC_plan_structure*.py` | `higdon_structure_manual_entry.csv`, `layerC_plan_structure_ours*.csv` |
| Hash-seed invariance | E2, E3 | `../posthoc/metrik_rq.py`, E3 regression test | no separate log was kept |
| Pace recall (supplementary) | - | `layer_a.py` | `layerA_llm_qwen2.5_3b.csv` (column `raw` holds the replies) |
| Whole plan, 20 calls | E1 (by date order; not verifiable) | `layerB2_replication*.py` | `layerB2_replication*.csv`; calibration in `layerB2_calibration_*.json` |
| One week per call, v1 | same | `layerB2_perweek.py` | `layerB2_perweek.csv` |
| One week per call, v2 (Tables VI-VIII) | E1 | `layerB2_perweek_v2.py`, `../posthoc/entri_tambahan.py` | `layerB2_perweek_v2.csv`, `layerB2_perweek_v2_raw.jsonl` |
| Mutation test of the validator (RQ3) | E1 | `mutation/mutation_test.py` | `mutation/mutation_spec.json`, `mutation/mutation_cases.json`, `mutation/mutation_testing_results.csv` |

The reference schedules of the model runs were not saved. `posthoc/reference_schedule_check.py` shows what supports the schedules regenerated with E1.

The mutation test was added after the other results were known. Its inserted sentences were written for this study.

## Not included

- Raw model outputs of the whole-plan and v1 runs: they were not saved.
- The word list and reader labels for the rest-day search (RQ3): not saved.
- The copyrighted book tables of the VDOT method themselves. The values typed from them for the cross-check are in `evaluation/book_crosscheck_manual_entry.csv`.
- Server logs, the application database, and any secrets. Console output of the runs is in `logs/`, with the local folder path removed.

## Running

From the package root, with the packages of `code/E3/backend/requirements.txt` installed:

    python posthoc/entri_tambahan.py
    python posthoc/metrik_rq.py
    python posthoc/reference_schedule_check.py
    python posthoc/verdict_check.py
    python evaluation/mutation/mutation_test.py
    cd code/E3/backend && python -m pytest tests/test_rule_engine_determinism.py

The scripts in `evaluation/` that call a model need a local Ollama server. Several refuse to overwrite their recorded result files. A new run is a new experiment and will not reproduce the recorded model outputs.

## Changes made for this package

Local absolute paths in scripts were replaced by relative ones, commit identifiers were removed from usage notes, and institution names in the application metadata (`app/main.py`) were neutralized. Application logic and recorded data are unchanged.

## One-command check

    python reproduce_all.py

`reproduce_tables.py` compares recomputed values with the values printed in the manuscript (Tables IV to VIII and the numbers in the text).
Not reproducible from this package: the run dates in Table III, the values typed by hand from the calculator, the book and the web program
(only the typed entries are included), and anything that needs the unsaved whole-plan and v1 responses.

Added: `logs/` (console output of the runs, local folder path removed), `evaluation/book_crosscheck_manual_entry.csv`, `E2_to_E3.diff`,
`environment/`.
