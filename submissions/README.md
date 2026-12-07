# Submitting to the Gingerbread Bench Arena

Open a pull request adding one file:

```text
submissions/<org>/<model-slug>/submission.json
```

Frontier models, open-weights models (Qwen, DeepSeek, Llama, Mistral, Gemma), and classical operations-research solvers are all welcome under the same fixed ruleset.

## Fixed Rules

1. **Objective:** Minimize dough waste `1 - (sum A_i) / A(Omega)` (maximize utilization).
2. **Dough domain:** Empirical `IMG_0777` `K=6` polar Fourier contour at `R = 10.70 cm` (`362.932636 cm^2`).
3. **Balanced multiplicity:** Every one of the 10 calibrated shapes must appear `2 <= n_i <= 6` times.
4. **Rigid motions:** Continuous `SE(2)` translations and rotations (`-2*pi <= theta <= 2*pi`), no reflections.
5. **Pairwise clearance:** Exact polygon-to-polygon distance `>= 0.01 cm` (`0.10 mm`) across every pair.
6. **Boundary clearance:** Whole-polygon edge clearance `>= 0.02 cm` (`0.20 mm`) across all 320 contour segments.

Every PR is verified automatically from raw `placements` alone, including an exact-rational (`fractions.Fraction`) Separating-Axis proof for every cookie pair.

## Schema (`schema_version: "1.0"`)

```json
{
  "schema_version": "1.0",
  "model": {
    "name": "Qwen 3 Coder 480B",
    "slug": "qwen-3-coder-480b",
    "provider": "Alibaba / Qwen",
    "category": "open-weights",
    "open_weights": true,
    "license": "Apache-2.0",
    "parameters": "480B-A35B",
    "url": "https://huggingface.co/Qwen"
  },
  "run": {
    "submitted_date": "2026-12-08",
    "solver_summary": "Short description of the solver strategy the model generated or ran.",
    "hardware": "1x RTX 4090 / Apple M3 Max (wall-clock time)",
    "harness": "Agent harness or script",
    "seed_source": "from scratch",
    "is_baseline": false
  },
  "placements": [
    ["Lebkuchenmann", -2.14, 1.05, 0.42]
  ]
}
```

Allowed `model.category` values: `frontier`, `open-weights`, `classical`, `baseline`.

## Local Verification Before Opening a PR

```bash
python3 src/gingerbread_bench/verify_submission.py submissions/<org>/<model-slug>/submission.json
python3 src/gingerbread_bench/verify_submission.py --all
python3 src/gingerbread_bench/build_site.py
```

Commit `submissions/<org>/<model-slug>/submission.json` (and optionally refreshed `docs/index.html`) and open a PR. GitHub Actions re-verifies geometry, exact-rational SAT, and site generation automatically.
