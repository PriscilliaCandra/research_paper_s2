# Artifact package

Material for the paper "A Technical Failure Analysis of a Rule-Based Running Training Planner with LLM Schedule Reproduction" (ICIMPACT 2027). All runner profiles are synthetic; no personal data is included.

## Research scope

The paper evaluates one rule-based running training planner and local LLMs asked to reproduce its schedule. It checks five technical properties: agreement with reference tools, adherence to the planner's own progression rules, stability across Python hash seeds, validator-checked LLM schedules, and rest-day contradictions in the free text. It does not evaluate training effectiveness, safety, or coaching quality. The LLM results are exploratory and apply only to the profiles, prompts, models, and settings used.

## Directory structure

| Path | Content |
|---|---|
| `code/E1/` | Engine before the session-allocation revision; used for the "before" compliance check and for all LLM runs (RQ2, RQ3) |
| `code/E2/` | Engine with the allocation revision; "after" compliance check and the hash-seed test before the fix |
| `code/E3/` | E2 plus the one-line quality-day fix, with the regression test `tests/test_rule_engine_determinism.py` |
| `E2_to_E3.diff` | The E3 fix as a diff |
| `evaluation/` | Experiment scripts, the 30 synthetic profiles, recorded results, raw prompt B outputs, manually entered reference values |
| `evaluation/mutation/` | Mutation test of the validator: specification, generated cases, script, recorded results |
| `posthoc/` | Offline scripts that recount reported numbers from the stored files |
| `logs/` | Console output of the model runs (local folder paths removed) |
| `environment/` | What is known about the run environment and models |
| `CONFIGURATION.md` | Recorded run settings, and what was not recorded |
| `MANIFEST.md` | Every file group: function, availability, whether it is needed for reproduction, limits |
| `MANIFEST.sha256` | SHA-256 of every file |
| `reproduce_tables.py`, `reproduce_all.py` | One-command offline checks |

## Naming used in the scripts

The scripts were written before the final manuscript and use older names:

| In scripts and file names | In the paper |
|---|---|
| "one week per call, v1", `layerB2_perweek.*` | prompt A |
| "one week per call, v2", `layerB2_perweek_v2.*` | prompt B |
| "whole plan", `layerB2_replication*` | whole-plan calls |
| `reproduce_tables.py` "Table IV" (calculator, book) | Table III |
| `reproduce_tables.py` "Table V" (compliance) | Table IV |
| `reproduce_tables.py` "Table VI" (first failures) | Table V |
| `reproduce_tables.py` "Table VII" (prompt B metrics) | Table VI |
| `reproduce_tables.py` "Table VIII quotes" | Table VII |

## Software requirements

- Python 3.11 (the package was checked with Python 3.11.9 on Windows; the Python version of the original runs was not recorded).
- The packages in `code/E3/backend/requirements.txt` (`pip install -r code/E3/backend/requirements.txt`). The offline checks need only the engine modules and `pytest`.
- Model runs only: a local Ollama server with `qwen2.5:3b`, `llama3.2:3b`, `qwen2.5:7b`, `llama3.1:8b`. Not needed for any check below.

## Reproduction steps (offline, no model calls)

From the package root:

    python reproduce_all.py

This runs, in order: `reproduce_tables.py`, `posthoc/verdict_check.py`, `posthoc/reference_schedule_check.py`, `posthoc/metrik_rq.py`, `posthoc/entri_tambahan.py`, `evaluation/mutation/mutation_test.py`, and the E3 regression test. The RQ2 diagnostic figures of Section IV-B are recounted separately:

    python posthoc/rq2_diagnostic_check.py

### Expected outputs

| Command | Expected result |
|---|---|
| `reproduce_all.py` | Every `reproduce_tables.py` line starts with `MATCH`, the final line is `failed: none`, exit code 0 |
| `reproduce_tables.py` | Recomputed values equal the printed values for Tables III-VII and the numbers in the text |
| `posthoc/metrik_rq.py` | Calculator differences (e.g. easy fast end median 14, max 44 s/km); compliance before/after (27 oversized-session weeks to 0; taper 7 to 4 profiles); 8 of 127 day selections seed-dependent before the fix, 0 after; pass counts 1/20, 6/80, 19/80 |
| `posthoc/entri_tambahan.py` | qwen 62/62 first-object entries matching, 6 additional; llama 132/132 matching, 86 additional of which 62 match the requested week (24 deviate) |
| `posthoc/rq2_diagnostic_check.py` | Week-number failures 48/80 (prompt A, all returned week 1) and 1/80 (prompt B); llama's 86 additional entries all lie in 81 week objects labeled as other weeks, 24 of them deviating |
| `evaluation/mutation/mutation_test.py` | 19 passing outputs; 95 of 95 contradicting copies and 57 of 57 control copies accepted; identical to the recorded cases |
| E3 regression test | 1 passed |

The hash-seed check in `posthoc/metrik_rq.py` starts Python subprocesses with fixed `PYTHONHASHSEED` values 0-11; it takes a few minutes.

## What can and cannot be reproduced

Reproducible from this package without model calls:
- every number in Tables III-VII and the related numbers in the text, recomputed from the stored files;
- the hash-seed result (re-executed with E2 and E3);
- the validator verdicts of the 80 prompt B calls, re-run on the stored raw outputs;
- the mutation test (re-executed).

Not reproducible:
- **Raw model outputs of the whole-plan and prompt A runs: they were not saved.** Those runs can be checked only through their recorded validator outcomes (`layerB2_replication*.csv`, `layerB2_perweek.csv`). No responses were reconstructed.
- New model calls do not regenerate the recorded outputs: sampling seeds and model digests were not recorded, and the Ollama version of every run is not known (see `CONFIGURATION.md`). A new run is a new experiment.
- The reference schedules given to the models were not saved; they are regenerated with E1 (`posthoc/reference_schedule_check.py` shows what supports this).
- Values read from the VDOT Running Calculator app and the book were entered by hand; only the typed entries are included, not the sources.
- The rest-day review of RQ3 (Table VII) was done by one reader without a saved rubric; only the quoted passages are checked by the scripts.

## Limitations

- The E3 fix is included as code and as a diff; in the authors' working repository it is not committed.
- Analysis metrics, the two audit criteria, the pace threshold, and the mutation test were defined after the first results were seen.
- `evaluation/book_crosscheck_manual_entry.csv` contains a small number of values typed from a copyrighted book, for the cross-check only.

## Changes made for this package

Local absolute paths in scripts were replaced by relative ones, commit identifiers were removed from usage notes, and institution names in the application metadata (`app/main.py`) were neutralized; application logic is unchanged. `posthoc/rq2_diagnostic_check.py` was added for the camera-ready version.
