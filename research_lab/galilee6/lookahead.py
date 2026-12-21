"""Estimate the next stage from archived previews. Only a full clip can earn a score."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median, mean
from policy import BASE, SEEDS, LOCKED

DIR=Path(__file__).resolve().parent
ARCHIVE=json.loads((DIR/'previews.json').read_text())
ROWS=ARCHIVE['rows']
# A saved preview is tied to the program, sampler and reference assets that produced it.
INPUTS=DIR/'forecast-inputs.json'


def verify_inputs():
    for name,sha in json.loads(INPUTS.read_text()).items():
        if hashlib.sha256(Path(name).read_bytes()).hexdigest()!=sha:
            raise ValueError('Forecast inputs changed. Recalibrate the archive before use.')
    seen=set()
    for r in ROWS:
        key=r['scene'],r['seed'],r['cue']
        if key in seen or SEEDS[r['scene']]!=r['seed'] or r['seed']==LOCKED[r['scene']]:
            raise ValueError('Duplicate or held-out input')
        if not math.isfinite(r['px']) or r['px']<=0 or len(r['latent'])!=64:
            raise ValueError('Invalid preview')
        seen.add(key)


def model(records):
    # Pool once per scene. Two Embrace clips must not get two votes.
    scales={}
    for r in records:
        if 'actual' in r:
            scales.setdefault(r['scene'],[]).append(r['actual']/r['px'])
    if len(scales)<2:
        raise ValueError('Need matched renders from at least two scenes')
    factors=[v for group in scales.values() for v in group]
    return min(factors),median([median(g) for g in scales.values()]),max(factors)


def replay():
    checks=[]
    for r in ROWS:
        if 'actual' not in r:
            continue
        others=[a for a in ROWS if a['scene']!=r['scene']]
        scaled=model(others)[1]*r['px']
        checks.append(dict(scene=r['scene'],cue=r['cue'],predicted=round(scaled,5),actual=r['actual'],
                           error=abs(scaled-r['actual']),rawError=abs(r['px']-r['actual'])))
    return dict(pairs=len(checks),mae=round(mean(c['error'] for c in checks),5),
                rawMae=round(mean(c['rawError'] for c in checks),5),checks=checks)


def project(r,scales):
    s=r['scene']
    # This only predicts the magnitude of motion. The active fraction, shape, action
    # and appearance requirements are separate and unchanged on the final file.
    threshold=max(.65,.70*BASE[s]['raw']['local_px'])
    lo,mid,hi=[a*r['px'] for a in scales]
    solid=(r['unique']==33 and r['window']>=1.1 and r['minChange']>=.32 and
           r['maxChange']<=45 and r['headCoverage']>=.25 and
           not set(r['flags']).intersection({'cut or severe discontinuity','repeat or freeze','first frame mismatch'}))
    if not solid:
        decision='blocked'
    elif mid>=threshold:
        decision='consider'
    elif hi>=threshold:
        decision='uncertain'
    else:
        decision='defer'
    return dict(scene=s,cue=r['cue'],preview=r['px'],low=round(lo,5),middle=round(mid,5),
                high=round(hi,5),floor=round(threshold,5),decision=decision)


def shortlist(rows):
    # Recover promising branches discarded for low local action. Never retest a known outcome.
    untried=[r for r in rows if 'actual' not in r]
    scale=model(ROWS)
    forecasts=[project(r,scale) for r in untried]
    candidates=[f for f,r in zip(forecasts,untried)
                if (r['px']<.30 or r['active']<.12) and f['decision'] in ('consider','uncertain')]
    # Favor an adequate low scenario over pushing motion above the minimum arbitrarily.
    def key(f):
        return (f['low']>=f['floor'],f['middle']>=f['floor'],min(1,f['low']/f['floor']),-f['cue'])
    return forecasts,max(candidates,key=key,default=None)


def reserve(scene,drafts):
    # Applied only if every normal choice was rejected. Frozen previews get no exception.
    options=[]
    for r in drafts:
        v,a=r['vision'],r['raw']
        options.append(dict(scene=scene,cue=r['cue'],px=a['local_px'],active=a['active'],
            minChange=a['min_change'],maxChange=a['max_change'],unique=r['unique'],
            flags=r['flags'],window=v['window_distance'],headCoverage=v['head_coverage']))
    return shortlist(options)[1]


def prepare():
    verify_inputs()
    candidates,chosen=shortlist(ROWS)
    if chosen is None:
        raise ValueError('No new candidate meets the recovery rule')
    return dict(source=ARCHIVE['previewRun'],calibration=ARCHIVE['diagnosticRun'],
        replay=replay(),forecast=chosen,alternatives=candidates,
        matched=len(ROWS)-len(candidates),cached=len(ROWS),budget=1)


def check(prediction,result):
    actual=result['raw']['local_px']
    return dict(actual=actual,absoluteError=round(abs(actual-prediction['middle']),5),
                withinObservedRange=prediction['low']<=actual<=prediction['high'],
                clearedMotionFloor=actual>=prediction['floor'])


if __name__=='__main__':
    print(json.dumps(prepare(),indent=1))
