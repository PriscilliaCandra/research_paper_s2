# Configuration record

## Model runs (as set in the scripts)

| Run | Models | num_ctx | num_predict | Other |
|---|---|---|---|---|
| Whole plan | qwen2.5:3b, llama3.2:3b, qwen2.5:7b, llama3.1:8b | 32768 | 24000 | no sampling parameter, no seed, no JSON mode |
| One week per call (v1, v2) | qwen2.5:3b, llama3.2:3b | 8192 | 4096 | same |
| LLM pace estimation | qwen2.5:3b | 16384 | 512 | same |

Prompts: `app/ai/prompts.py` of E1, with the per-week changes written in the scripts. API: Ollama `/api/generate` on the local machine.

## Environment

- Ollama: a server log dated 28 October 2026 reports version 0.40.11 on a machine with an NVIDIA GeForce RTX 4060 Laptop GPU. Whether the same server version served every run was not recorded.
- Model digests: not recorded.
- Python and operating system at the time of the runs: not recorded. This package was assembled on Windows 11 with Python 3.11; that is not a record of the run environment.
- Dependencies: `code/*/backend/requirements.txt`.

## Hash-seed test

- All 127 training-day selections, one test profile, PYTHONHASHSEED 0 to 11, E2 and E3 (`posthoc/metrik_rq.py`).
- Regression test: 8 day selections, seeds 0 to 5, E3.
- 30 profiles, seeds 0 and 7, E2 and E3.

## Reference values

- Synthetic profiles: seed 20261026.
- VDOT Running Calculator: version 2.19.0, manual entry on 27 October 2026.
