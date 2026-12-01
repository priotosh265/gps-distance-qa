"""Synthetic GPS distance QA demo. Dataset is fictional; road_dist_m is synthetic ground truth."""
from __future__ import annotations
import csv, math
from collections import defaultdict
from datetime import datetime, timezone, timedelta
from pathlib import Path

JST = timezone(timedelta(hours=9))
EARTH_R_M = 6_371_008.8


def haversine_m(a, b):
    lat1, lon1 = map(math.radians, (float(a['lat']), float(a['lon'])))
    lat2, lon2 = map(math.radians, (float(b['lat']), float(b['lon'])))
    dlat, dlon = lat2-lat1, lon2-lon1
    h = math.sin(dlat/2)**2 + math.cos(lat1)*math.cos(lat2)*math.sin(dlon/2)**2
    return 2*EARTH_R_M*math.asin(min(1, math.sqrt(h)))


def read_pings(path):
    with open(path, newline='', encoding='utf-8') as f:
        return list(csv.DictReader(f))


def dedupe_keep_first(rows):
    seen, out = set(), []
    for r in rows:
        key = (r['driver_id'], r['ts_utc'])
        if key not in seen:
            seen.add(key); out.append(r)
    return out


def check_noise(rows):
    """Flags from synthetic road-offset field; speeds are computed from coordinates.
    Note: road_dist_m is synthetic ground truth, not a production road-map matcher.
    """
    unique = dedupe_keep_first(rows)
    by_driver = defaultdict(list)
    for r in unique: by_driver[r['driver_id']].append(r)
    flags = {}
    for driver, items in by_driver.items():
        items.sort(key=lambda r: r['ts_utc'])
        for i, r in enumerate(items):
            reasons=[]
            road_m=float(r['road_dist_m'])
            if road_m > 100: reasons.append('OFF_ROAD_GT_100M')
            if i:
                prev=items[i-1]
                secs=(datetime.fromisoformat(r['ts_utc'].replace('Z','+00:00'))-datetime.fromisoformat(prev['ts_utc'].replace('Z','+00:00'))).total_seconds()
                if secs > 0:
                    speed=haversine_m(prev,r)/secs*3.6
                    if speed > 150:
                        # A speed spike on a segment touching an off-road point is attributed
                        # to that off-road point, not the adjacent clean ping. If neither
                        # endpoint is >100m off road, attribute to the later ping.
                        prev_off=float(prev['road_dist_m']) > 100
                        curr_off=float(r['road_dist_m']) > 100
                        target = prev if prev_off and not curr_off else r
                        target_key=(driver,target['ts_utc'])
                        flags.setdefault(target_key,[]).append(f'SPEED_GT_150_KMH ({speed:.1f})')
            if reasons: flags[(driver,r['ts_utc'])]=reasons
    return flags


def daily_distance(rows, reject_noise=False, use_labels=False):
    """Distance segments when both endpoints are in the demo campaign zone.
    Zone is a synthetic bounding box around the clean track: lat 9.995..10.032,
    lon -30.001..-29.944. Segment assigned to JST date of its starting ping.
    """
    filtered=dedupe_keep_first(rows)
    if reject_noise:
        if use_labels:
            filtered=[r for r in filtered if int(r['is_noise']) == 0]
        else:
            flags=check_noise(rows)
            filtered=[r for r in filtered if (r['driver_id'],r['ts_utc']) not in flags]
    groups=defaultdict(list)
    for r in filtered: groups[r['driver_id']].append(r)
    zone=(9.995,10.032,-30.001,-29.944)
    out=defaultdict(float)
    for driver, items in groups.items():
        items.sort(key=lambda r:r['ts_utc'])
        for a,b in zip(items,items[1:]):
            # Segment only when both endpoints inside synthetic campaign bounding box.
            def inside(p): return zone[0] <= float(p['lat']) <= zone[1] and zone[2] <= float(p['lon']) <= zone[3]
            if not (inside(a) and inside(b)): continue
            t=datetime.fromisoformat(a['ts_utc'].replace('Z','+00:00')).astimezone(JST)
            out[(driver,t.date().isoformat())]+=haversine_m(a,b)
    return dict(out)


def summarize(rows):
    flags=check_noise(rows)
    labels={(r['driver_id'],r['ts_utc']) for r in rows if int(r['is_noise'])==1 and int(r['is_duplicate'])==0}
    tp=len(labels & set(flags)); fp=len(set(flags)-labels); fn=len(labels-set(flags))
    before=daily_distance(rows,False)
    after=daily_distance(rows,True)
    oracle=daily_distance(rows,True,use_labels=True)
    keys=sorted(set(before)|set(after)|set(oracle))
    return flags, {'tp':tp,'fp':fp,'fn':fn,'flag_count':len(flags)}, before, after, oracle, keys

if __name__=='__main__':
    import argparse
    ap=argparse.ArgumentParser(description='Run synthetic GPS noise QA and distance comparison')
    ap.add_argument('--csv',default=str(Path(__file__).parent.parent/'data'/'synthetic_gps.csv'))
    args=ap.parse_args()
    rows=read_pings(args.csv)
    flags,metrics,before,after,oracle,keys=summarize(rows)
    print(f'Dataset: SYNTHETIC | rows={len(rows)}')
    print(f'Checker: flagged={metrics["flag_count"]} | TP={metrics["tp"]} FP={metrics["fp"]} FN={metrics["fn"]}')
    print('Driver | JST day | Before km | Fixed km | Label-reference km | Change km')
    for d,day in keys:
        b=before.get((d,day),0); f=after.get((d,day),0); ref=oracle.get((d,day),0)
        print(f'{d} | {day} | {b/1000:.3f} | {f/1000:.3f} | {ref/1000:.3f} | {(f-b)/1000:+.3f}')
    print(f'Total: before={sum(before.values())/1000:.3f} km fixed={sum(after.values())/1000:.3f} km reference={sum(oracle.values())/1000:.3f} km')
    print('Flagged sample (up to 8):')
    for (driver,ts),why in list(flags.items())[:8]: print(f'  {driver} {ts}: {", ".join(why)}')
