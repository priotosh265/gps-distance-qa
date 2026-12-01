# Intent — Synthetic GPS distance QA

## Customer problem
Advertisers are charged for kilometres inside campaign zones, while drivers receive payment based on those kilometres. GPS noise can inflate or suppress distance and damage trust in both invoices and payouts.

## Defects ranked from the Hour 1 synthetic analysis
1. **GPS noise retained:** +15.853 km (+25.69%) in the earlier analyzer's isolated comparison; directly changes billable/payout kilometres. Chosen to fix.
2. **UTC day instead of JST day:** campaign total nets to ~0 km but 77.945 km is assigned to the wrong driver-day, harming daily billing and payout records.
3. **Out-of-order points not sorted:** earlier isolated comparison measured +5.032 km from zig-zag segments.

Duplicates were also measured (+0.061 km) but not ranked top three based on this dataset's measured impact. These values came from the Hour 1 analysis and are not reproduced by this scoped tool; see limitations.

## Numeric acceptance targets (pre-fix)
- At least 2,000 synthetic pings.
- 120 known off-road noise rows flagged (100% recall); zero flags on non-noise rows (0 false positives).
- Noise is >100 m from the fictional road; clean points are <=10 m, so the dataset intentionally has a clear separation.
- Corrected daily distance within 1 m of an independent label-based reference for every driver/JST-day cell.
- Legacy unfiltered distance must fail the same 1 m acceptance check.

## Scope selected
Filter off-road noise and prove its effect. This repo also deduplicates by driver/timestamp, sorts by timestamp, assigns segments to JST day of the starting ping, and applies a demonstration zone box. It does not attempt production map matching, reconstruct the original campaign zone, fix every defect, or build a UI.
