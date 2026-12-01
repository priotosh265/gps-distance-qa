from pathlib import Path
import pytest
from src.gps_qa import read_pings, summarize
DATA=Path(__file__).parents[1]/'data'/'synthetic_gps.csv'

def test_checker_flags_noise_without_false_positives():
    rows=read_pings(DATA)
    _,metrics,_,_,_,_=summarize(rows)
    assert metrics['tp']==120
    assert metrics['fp']==0
    assert metrics['fn']==0
    assert metrics['flag_count']==120

def test_fixed_distance_matches_independent_label_reference_within_one_meter():
    rows=read_pings(DATA)
    _,_,before,fixed,reference,keys=summarize(rows)
    assert keys
    for key in keys:
        assert abs(fixed.get(key,0)-reference.get(key,0)) <= 1.0, (key,fixed.get(key,0),reference.get(key,0))

def test_regression_proves_legacy_unfiltered_calculation_fails_acceptance():
    rows=read_pings(DATA)
    _,_,legacy,fixed,reference,keys=summarize(rows)
    # The old implementation is intentionally expected to violate the <=1 m acceptance rule.
    with pytest.raises(AssertionError):
        for key in keys:
            assert abs(legacy.get(key,0)-reference.get(key,0)) <= 1.0
    # Corrected implementation passes the same acceptance check.
    for key in keys:
        assert abs(fixed.get(key,0)-reference.get(key,0)) <= 1.0

def _ping(driver, ts, lat=10.0, lon=-30.0, road_m=0.0, duplicate=0):
    return {'driver_id':driver,'ts_utc':ts,'lat':str(lat),'lon':str(lon),
            'road_dist_m':str(road_m),'is_noise':'0','is_duplicate':str(duplicate)}

def test_road_offset_threshold_is_strictly_greater_than_100m():
    from src.gps_qa import check_noise
    rows=[_ping('D','2026-11-28T00:00:00Z',road_m=100.0),
          _ping('D','2026-11-28T00:00:10Z',road_m=100.01)]
    flags=check_noise(rows)
    assert ('D','2026-11-28T00:00:00Z') not in flags
    assert ('D','2026-11-28T00:00:10Z') in flags

def test_speed_threshold_flags_ping_when_implied_speed_exceeds_150():
    from src.gps_qa import check_noise
    # About 600m in 10 seconds (~216 km/h), with no road-offset flags.
    rows=[_ping('D','2026-11-28T00:00:00Z',lat=10.0),
          _ping('D','2026-11-28T00:00:10Z',lat=10.0054)]
    flags=check_noise(rows)
    assert ('D','2026-11-28T00:00:10Z') in flags
    assert any('SPEED_GT_150_KMH' in r for r in flags[('D','2026-11-28T00:00:10Z')])

def test_duplicate_timestamp_counts_once_and_out_of_order_is_sorted():
    from src.gps_qa import dedupe_keep_first
    rows=[_ping('D','2026-11-28T00:00:10Z',lon=-29.999),
          _ping('D','2026-11-28T00:00:00Z',lon=-30.0),
          _ping('D','2026-11-28T00:00:10Z',lon=-29.998,duplicate=1)]
    unique=dedupe_keep_first(rows)
    assert len(unique)==2
    ordered=sorted(unique,key=lambda r:r['ts_utc'])
    assert ordered[0]['ts_utc'].endswith('00Z')
    assert ordered[1]['lon']=='-29.999'
