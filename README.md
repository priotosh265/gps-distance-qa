# Synthetic GPS Noise QA

A small reproducible QA demo. **All records are synthetic.** The CSV's `road_dist_m` column is synthetic ground-truth distance from the fictional road; this demo uses it to identify off-road points. This is not a road-matching implementation.


## Run

Python 3.10+ recommended.


```bash
python -m pytest -q
python -m src.gps_qa
```
Or run both with `./run.sh`.

## Checker behavior
- Dedupe: first arrival for each `(driver_id, ts_utc)`.
- Sort each driver by timestamp before calculating speeds and segments.
- Flag `road_dist_m > 100` as `OFF_ROAD_GT_100M`.
- Flag speeds above 150 km/h; when a spike touches an off-road point, attribute it to that endpoint to avoid blaming the neighboring clean ping.
- Zone is a demo rectangle (lat 9.995..10.032, lon -30.001..-29.944); segments count only when both endpoints are in it and are assigned to the JST date of the start point.
- Fixed result filters detected points; reference uses the dataset's `is_noise` labels solely as a test oracle.

## Limitations
The dataset does not include road centerline or campaign-zone geometry. `road_dist_m` is a synthetic precomputed value and cannot be derived from GPS coordinates alone without a road map/centerline. The demonstration bounding box and calculated totals are therefore illustrative, not suitable for billing. It does not fix duplicate handling, late arrival policy, or production zone geometry beyond its minimal sorting/deduping/day assignment behavior.
#
