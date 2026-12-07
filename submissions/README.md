# Submitting to the Gingerbread Bench Arena

Open a pull request adding **one** file under your GitHub username:

```text
submissions/<github-username>/<model-slug>/submission.json
```

Do **not** edit `docs/index.html`, `docs/leaderboard.json`, or files under `src/gingerbread_bench/` in a submission PR. Once your PR passes verification and merges into `main`, GitHub Actions automatically rebuilds the leaderboard and Cloudflare Pages deploys it — avoiding merge conflicts even when dozens of PRs are open at once.

Frontier models, open-weights models and classical operations-research solvers are all welcome under the same rules.

## The Six Immutable Rules

1. **Objective.** Minimize dough waste ρ = 1 − Σ nᵢAᵢ / A(Ω), measured against the exact Parseval area A(Ω) = 362.9326 cm². Ties are broken by earliest submission timestamp, then larger pairwise clearance d_min.
2. **Fixed dough.** Ω is the `IMG_0777` K = 6 polar Fourier contour at R = 10.70 cm. Containment is tested against its 320-gon Ω₃₂₀.
3. **Balanced quotas.** Each of the ten calibrated v2.0 cutters appears at least 2 and at most 6 times.
4. **Rigid motions only.** Each copy is a translation and rotation (θ ∈ [−2π, 2π]) of its cutter. No reflection, no scaling.
5. **Clearances.** Every pair of cookies keeps a polygon distance of at least 0.10 mm. Every cookie lies inside Ω₃₂₀ with at least 0.20 mm to all 320 boundary segments. Both are checked in float64.
6. **Exact disjointness.** With vertices rounded to 10⁻⁶ cm, every pair of cookies must be separated by strict lines in exact rational arithmetic.

Every pull request is verified from the raw `placements` alone. Self-reported metrics are ignored.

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

`run.seed_source` must say where the run started: `from scratch`, or the layout it was warm-started from. `run.hardware` should include the wall-clock time. Both appear in the lineage table of the paper and the README.

## Local Verification Before Opening a PR

```bash
python3 src/gingerbread_bench/verify_submission.py submissions/<github-username>/<model-slug>/submission.json
```

Commit **only** `submissions/<github-username>/<model-slug>/submission.json` and open a pull request. GitHub Actions verifies your submission with the base branch's verifier; after merge, `rebuild-site.yml` automatically regenerates `docs/index.html` and `docs/leaderboard.json`.
