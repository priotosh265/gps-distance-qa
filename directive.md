# AI directive and verification notes

## Prompt used (reproducible summary)
"Using only this clearly synthetic CSV, build a small Python CLI checker for GPS noise. Do not treat the `is_noise` label as the detection input; use `road_dist_m > 100` as the synthetic road-offset measurement. Deduplicate by driver + timestamp, sort each driver's records by timestamp, calculate implied speed between consecutive points, and flag speed above 150 km/h. For this dataset, when a speed spike is adjacent to an off-road point, attribute it to that off-road point to avoid falsely flagging its clean neighbor. Report flagged driver/time and reasons. Compare unfiltered distance to filtered distance per driver and JST day. Add pytest checks for 120 TP, zero FP/FN, fixed-vs-label reference within 1 m, and legacy failing that same tolerance. Make all assumptions and limitations explicit."

## AI output reviewed/corrected
- The first test run failed: speed spikes touching off-road pings caused 77 false positives by marking neighboring clean points.
- Corrected attribution so a speed spike touching a point with synthetic road offset >100 m is attributed to that off-road endpoint; if neither endpoint is off-road, attribute to the later endpoint.
- Re-ran tests: all three pass; checker reports 120 flags, 120 TP, 0 FP, 0 FN.
- Distance figures from this scoped implementation are substantially different from Hour 1's figures. The original road centerline/campaign zone geometry is not included in the CSV, so this CLI uses an explicit demo bounding box and does not claim to reproduce the earlier reference totals or production distance.
- I checked library availability in this environment. `pytest`, `shapely`, and `geopy` are installed; `haversine` package is not installed. This implementation uses Python stdlib `csv`, `math`, and datetime/timezone; it does not use Shapely or geopy because road geometry is absent and changing the distance function would complicate matching this CSV-derived reference.
