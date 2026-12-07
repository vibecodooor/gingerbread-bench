# Go for a frozen-solver transfer trial

The winning solver changed on the twin-lobe sheet at both seeds. Multi-angle greedy won on the other three sheets. This supports a larger trial with held-out contours. Four public contours and two seeds give limited evidence about how often the ranking will change.

## Pilot results

Verified utilization is the percentage of sheet area covered by cutters. Each cell gives the results for seeds 17 and 41, in that order. Both deterministic searches returned the same score on their two runs.

| Sheet | Axis-aligned row grid | Multi-angle greedy | Randomized multistart |
| --- | ---: | ---: | ---: |
| Classic organic | 45.88 / 45.88 | **49.87 / 49.87** | 49.18 / 49.73 |
| Elongated ribbon | 47.67 / 47.67 | **49.73 / 49.73** | 49.18 / 49.18 |
| Indented kidney | 47.67 / 47.67 | **51.66 / 51.66** | 49.32 / 49.18 |
| Twin lobe | 46.84 / 46.84 | 48.36 / 48.36 | **49.32 / 49.18** |

The best layouts used different cutter mixes even when the solver stayed the same. Greedy placed three diamonds, three elbows and two forks on Classic. On the ribbon it placed two diamonds, two elbows and three forks. The twin-lobe winning margin was 0.96 and 0.83 percentage points. Neither layout establishes the optimal mix.

### What the pilot measured

All four sheets have the Classic contour's analytic area of 362.93 cm². To isolate sheet geometry, each run used the same six new silhouettes. Their areas in cm² are tile 12, diamond 9, house 17.5, elbow 11, horseshoe 11 and fork 14. Each cutter must appear two to six times. The Classic row uses the original sheet with these six cutters.

Each solver received two seconds on one Apple M5 Max, including raster and FFT setup. The solvers visited the same 0.32 cm grid. Row grid scanned rows or columns at zero rotation. Greedy searched four rotations in 45° increments. Multistart used the same rotations and varied the scan direction and cutter order by seed. The two deterministic methods cycled through cutter orders. Each solver retained its best complete layout before the deadline. The 24 searches consumed 48.00 seconds in total.

After each search, the verifier reconstructed every polygon from its saved pose. All 24 layouts met the quotas, the 0.10 mm pairwise gap and the 0.20 mm whole-polygon clearance to the 320 boundary segments. The smallest measured gaps were 1.58 mm between cutters and 1.89 mm at the boundary. The conservative raster leaves space that a continuous solver could use. These are float64 clearance checks. The v2 exact-Q certificate covers the original cutter family.

Run `python3 scripts/run_v3_gonogo.py --out results/runs/v3-repeat.json` to repeat the pilot. Wall-clock deadlines can change the number of starts completed. The archive includes every pose, score, clearance, seed and search time. [Pilot results](../results/v3_gonogo.json)

## Proposed v3.0 protocol

| Track | Instances | Entry and score |
| --- | --- | --- |
| Classic | Published organic sheet and ten original cutters | Keep the open-layout leaderboard, six rules and exact-Q disjointness check. Score the verified area fraction. |
| New Sheets | Cross both cutter families with area-matched contours. Publish development cases. Commit hashes of the held-out contours and seeds before entries close. | Freeze the solver image, settings and dependencies before revealing the test inputs. Run it offline on the same hardware with one CPU core and one thread. Record the best valid pose list by 10 s, 1 min and 10 min, including preprocessing. |
| Kitchen Trial | Physically cut the Classic layout and one held-out layout with a matching cutter set | Record planned and successful cuts by shape, torn or merged pieces, handling time and leftover mass. Report realized intact cutter area alongside predicted area and the number of completed sets. |

For New Sheets, run five paired seeds per instance. At each deadline, verify complete polygons, copy quotas and the same clearance thresholds used in Classic. Extend exact-Q disjointness to the second cutter family before official scoring. A missing or infeasible layout earns zero. Rank solvers by the mean verified utilization over equally weighted sheet–family pairs and seeds at each deadline. Publish per-instance scores, failed runs, and winning mixes so a reversal remains visible.

For the Kitchen Trial, fix dough mass, thickness and temperature range. Randomize layout order across batches and record at least three repeats per layout. Report this physical result separately. Promote the frozen-solver track after a winner reversal repeats on held-out contours at an official budget with multiple seeds and stronger independent solvers.
