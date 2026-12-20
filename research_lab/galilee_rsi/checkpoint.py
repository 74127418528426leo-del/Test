"""Consume data only, plan the next batch and generate a phone-friendly GitHub report."""
import json
import math
import os
import time
from datetime import datetime, timezone
from pathlib import Path
from statistics import mean
from search import BASE, baseline, decision, plan
from chart import publish

OUT = Path('report')


def initial(now):
    return dict(start=now, phase='search', best=baseline(), tasks={}, rounds=[], results=[],
                tried={s: [] for s in BASE}, verified={}, failed_batches=0, reason='')


def validate(r, task):
    if any(r.get(k) != v for k, v in task.items()):
        raise ValueError('task mismatch')
    if set(r['metrics']) != set(BASE[task['scene']]['metrics']):
        raise ValueError('wrong metric set')
    if not all(0 <= v <= 100 for v in r['metrics'].values()):
        raise ValueError('invalid score')
    if abs(mean(r['metrics'].values()) - r['score']) > .001 or not math.isfinite(r['score']):
        raise ValueError('inconsistent score')
    if r['unique'] != 33 and not r['flags']:
        raise ValueError('duplicate frames')


def finish(st, reason):
    st.update(phase='done', reason=reason)


def advance(st, now, folder):
    n = len(st['rounds'])
    phase = st['phase'] if n else 'baseline'
    current = {}
    for ident, task in st['tasks'].items():
        label = f'take-{n}-{ident}'
        f = folder / label / 'result.json'
        # download-artifact v5 flattens a single match. validate() still binds it to one task.
        if not f.exists() and (folder / 'result.json').exists():
            f = folder / 'result.json'
        row = dict(trial=label, stage=n, id=ident, **task)
        try:
            result = json.loads(f.read_text())
            validate(result, task)
        except (KeyError, ValueError, OSError, TypeError) as e:
            print(f"Missing or invalid measurement for {label}: {e}")
            row.update(verdict='missing result')
        else:
            row.update(result)
            current[ident] = row
            s = task['scene']
            if phase == 'search':
                st['tried'][s].append(task['config'])
                row['verdict'] = decision(st['best'][s], row)
                if row['verdict'] == 'pass':
                    st['best'][s] = row.copy()
            else:
                row['verdict'] = 'paired test'
        st['results'].append(row)
    if phase == 'verify':
        for s, b in st['best'].items():
            if b['trial'] == 'V4.3':
                continue
            old, new = (current.get(s+'-'+arm) for arm in ('control', 'challenger'))
            verdict = 'incomplete pair'
            if old and new:
                verdict = decision(old, new)
                if old['flags'] and any(v != 'weak local action' for v in old['flags']):
                    verdict = 'unreliable control'
            st['verified'][s] = verdict
        finish(st, 'Paired test complete' if len(current) == len(st['tasks']) else 'Paired test incomplete')
    elif phase == 'search':
        st['failed_batches'] = 0 if current else st['failed_batches'] + 1
        if st['failed_batches'] >= 2:
            finish(st, 'Stopped after two failed batches')
        elif n == 3 or all(b['score'] == 100 and not b['flags'] for b in st['best'].values()):
            st['phase'] = 'verify'
            if not plan(st):
                finish(st, 'Search limit reached without an eligible gain')
    st['tasks'] = plan(st)
    st['rounds'].append(dict(index=n, phase=phase, stamp=now, elapsed=now-st['start'],
                             measured=len(current), scores={s:r['score'] for s,r in st['best'].items()},
                             score=mean(r['score'] for r in st['best'].values()),
                             passed=sum(1 for r in current.values() if r['verdict']=='pass')))
    if n >= 4 and st['tasks']:
        raise RuntimeError('Batch limit')


def main():
    stage = int(os.environ['STAGE'])
    now = int(time.time())
    st = initial(now) if stage == 0 else json.loads(Path('input/state.json').read_text())
    assert len(st['rounds']) == stage and (not stage or st['tasks'])
    advance(st, now, Path('incoming'))
    OUT.mkdir(exist_ok=True)
    (OUT/'state.json').write_text(json.dumps(st, indent=2, allow_nan=False)+'\n')
    publish(st, OUT, os.environ['GITHUB_REPOSITORY'], os.environ['GITHUB_RUN_ID'], os.environ['GITHUB_SHA'])
    matrix = dict(include=[{'id': x} for x in st['tasks']] or [{'id': 'skip'}])
    with open(os.environ['GITHUB_OUTPUT'], 'a') as f:
        print('matrix='+json.dumps(matrix, separators=(',', ':')), file=f)
        print('again='+('true' if st['tasks'] else 'false'), file=f)
    with open(os.environ['GITHUB_STEP_SUMMARY'], 'a') as f:
        print((OUT/'summary.md').read_text(), file=f)
    (OUT/'summary.md').unlink()
    print(datetime.fromtimestamp(now, timezone.utc), st['phase'], st['tasks'])


if __name__ == '__main__':
    main()
