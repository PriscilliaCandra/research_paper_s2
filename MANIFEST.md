# Manifest

"Needed" = needed to recompute the published numbers offline. File hashes are in `MANIFEST.sha256`.

| File or group | Function | Available | Needed | Access or reproducibility limits |
|---|---|---|---|---|
| `code/E1/backend/` | Engine, prompt, and validator before the allocation revision | Yes | Yes | Institution names in `app/main.py` neutralized; logic unchanged |
| `code/E2/backend/` | Engine after the allocation revision | Yes | Yes | Same neutralization |
| `code/E3/backend/` | E2 plus the quality-day fix and its regression test | Yes | Yes | Not committed in the authors' repository |
| `E2_to_E3.diff` | The E3 fix | Yes | No (reference) | - |
| `evaluation/profiles_30.json`, `make_profiles.py` | 30 synthetic profiles (seed 20261026) and their generator | Yes | Yes | - |
| `evaluation/layer_a.py`, `summarize_layer_a.py`, `layerA_engine_vs_reference.csv` | Re-implementation comparison | Yes | Yes | - |
| `evaluation/calculator_values_manual_entry.csv`, `layerC_vdot_comparison_results.csv` | VDOT Running Calculator values (Table III) | Yes | Yes | Entered by hand from the app (v2.19.0); the app itself is not included and its method is unknown |
| `evaluation/book_crosscheck_manual_entry.csv` | Book table values (Table III) | Yes | Yes | Typed by hand from a copyrighted book; the tables themselves are not included |
| `evaluation/higdon_structure_manual_entry.csv`, `layerC_plan_structure*` | Plan-structure context (not in the camera-ready tables) | Yes | No | Entered by hand |
| `evaluation/layerB_engine_audit*.py`, `layerB_*.csv` | Compliance before and after the revision (Table IV) | Yes | Yes | Audit criteria defined post hoc |
| `evaluation/layerA_llm_qwen2.5_3b.csv` | Supplementary LLM pace estimation (90 calls), replies in column `raw` | Yes | Yes | Seeds and digests not recorded |
| `evaluation/layerB2_calibration*` | Whole-plan calibration calls | Yes | No | - |
| `evaluation/layerB2_replication*.py`, `layerB2_replication*.csv` | Whole-plan runs (20 calls), recorded verdicts | Yes | Yes | **Raw responses not saved**; only verdicts and counts |
| `evaluation/layerB2_perweek.py`, `layerB2_perweek.csv` | Prompt A runs (80 calls), recorded verdicts | Yes | Yes | **Raw responses not saved**; only verdicts |
| `evaluation/layerB2_perweek_v2.py`, `layerB2_perweek_v2.csv`, `layerB2_perweek_v2_raw.jsonl` | Prompt B runs (80 calls): verdicts and raw responses | Yes | Yes | Raw responses stored; seeds and digests not recorded |
| `evaluation/mutation/` | Mutation test: spec, cases, script, results (152 copies) | Yes | Yes | Designed after the other results were known |
| `posthoc/metrik_rq.py` | Recounts Tables III-V figures and re-runs the hash-seed test | Yes | Yes | - |
| `posthoc/entri_tambahan.py` | Prompt B entry metrics (Table VI) | Yes | Yes | - |
| `posthoc/rq2_diagnostic_check.py` | RQ2 diagnostic figures of Section IV-B | Yes | Yes | Added for the camera-ready version |
| `posthoc/verdict_check.py` | Re-validates stored prompt B outputs against regenerated E1 schedules | Yes | Yes | Reference schedules were regenerated, not stored |
| `posthoc/reference_schedule_check.py` | Evidence for the regenerated reference schedules | Yes | Yes | Supports but does not prove identity |
| `reproduce_tables.py`, `reproduce_all.py` | One-command checks of Tables III-VII and text numbers | Yes | Yes | Script labels use older table numbers (mapping in `README.md`) |
| `logs/` | Console output of the model runs | Yes | No | Local paths removed |
| `environment/`, `CONFIGURATION.md` | Known settings and what was not recorded | Yes | No (context) | Python and OS of the runs not recorded |
| Whole-plan and prompt A raw responses | - | **No** | - | Not saved at run time; not reconstructed |
| RQ3 reader rubric and full labels | - | **No** | - | Not saved; only the quoted passages in Table VII exist |
| Reference schedules as given to the models | - | **No** | - | Regenerated with E1 |
| Model weights, Ollama server | - | No | Only for new runs | Public models; exact digests unknown |
