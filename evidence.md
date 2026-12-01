# Evidence — Hour 2–3 build and verification

All data is synthetic. The tool was run locally against `data/synthetic_gps.csv`.


## Reproduction

Run `./run.sh` (or `python -m pytest -q && python -m src.gps_qa`).

## Checker result

- Rows: 2,450
- Flagged: 120
- True positives: 120
- False positives: 0
- False negatives: 0


## Before/after distances from this scoped implementation

| Driver | JST day | Legacy (km) | Fixed (km) | Label reference (km) | Delta (km) |
|---|---|---:|---:|---:|---:|
| DRIVER_A | 2026-11-28 | 83.756 | 67.218 | 67.218 | -16.539 |
| DRIVER_A | 2026-11-29 | 100.004 | 81.839 | 81.839 | -18.164 |
| DRIVER_B | 2026-11-28 | 47.513 | 39.507 | 39.507 | -8.005 |
| DRIVER_B | 2026-11-29 | 125.900 | 96.252 | 96.252 | -29.648 |
| **Total** | | **357.173** | **284.816** | **284.816** | **-72.356** |

Totals rounded to 0.001 km; displayed rounding means row deltas may not sum exactly.

## Regression

The test suite has three tests:
1. Checker exactly finds 120 noise points and has 0 FP/FN.
2. Fixed distances match the label-based reference within 1 m for each driver/JST-day.
3. The same 1 m assertion is expected to raise for legacy (unfiltered) behavior and passes for fixed behavior.

Run output:

```
3 passed
Checker: flagged=120 | TP=120 FP=0 FN=0
Total: before=357.173 km fixed=284.816 km reference=284.816 km
```

The initial checker run failed due to 77 false positives. This was investigated and corrected by attributing a speed spike touching an off-road point to that off-road endpoint instead of the neighboring clean ping. After the correction, the checker and regression tests passed.

## Root cause and reused vs built

- **Root cause in the reference behavior:** noise points were included in distance accumulation, creating extra zig-zag distance.
- **Reused:** Python standard-library CSV parsing, datetime/timezone support, math/haversine implementation; pytest for tests.
- **Inspected:** Shapely and geopy are installed; the `haversine` package is not. No package was needed for this scoped synthetic check.
- **Built:** noise checker/report, timestamp dedupe and sort, distance comparison, regression tests, one-command runner.

## Important caveat

Hour 1's expected distance totals (61.712 km baseline and 77.565 km noise-kept) were not reproduced here. The uploaded CSV does not contain the original road centerline or campaign-zone polygon. This implementation uses a declared bounding box for demo zone inclusion and the `road_dist_m` field as synthetic road-offset ground truth. The 284.816 km fixed total is a repeatable result of these demo assumptions, not a validated billable distance. Do not present this as production-ready road matching.

## Still not solved

- Production road matching / road centerline-based 100 m distance calculation.
- Accurate campaign-zone polygon and boundary semantics.
- Full duplicate/retransmit policy, late-arrival processing and all edge cases.
- Verification of the Hour 1 defect-effect figures against their original generator/analyzer.
