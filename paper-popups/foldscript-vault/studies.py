"""Strict data input and reproducible studies for an eight-link paper vault."""
import hashlib
import itertools
import json
import math
from pathlib import Path

LINKS = 'RF RB S0 S1 U0 U1 V0 V1'.split()
FEET = 'a b q g qh q2 j3 k3'.split()
FIELDS = FEET + 'r0 r1 s0 s1 u0 u1 v0 v1'.split()
STOPS = 'Cy Cz Dy Dz Ey Ez Fy Fz'.split()
MAGS = (.025, .05, .1, .25, .5, 1.)
STOCK = (.22, .1, .02, .45)
ZEROS = (0.,) * 8


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def parse(data):
    def unique(items):
        require(len(items) == len(dict(items)), 'Duplicate JSON key')
        return dict(items)
    def invalid(_):
        raise ValueError('Invalid number')
    return json.loads(data, object_pairs_hook=unique, parse_constant=invalid), sha(data)


def read(path, limit=200000):
    p = Path(path)
    require(p.is_file() and p.stat().st_size <= limit, 'Expected a bounded regular file')
    return parse(p.read_bytes())


def exact(obj, keys):
    keys = keys.split() if isinstance(keys, str) else keys
    require(type(obj) is dict and set(obj) == set(keys), 'Expected fields ' + str(keys))


def number(x, lo, hi):
    require(type(x) in (int, float) and math.isfinite(x) and lo <= x <= hi,
            f'Expected a finite number between {lo} and {hi}')
    return x


def sequence(values, n, lo=-1., hi=1.):
    require(type(values) in (list, tuple) and len(values) == n, f'Expected {n} numbers')
    return tuple(number(x, lo, hi) for x in values)


def line(values):
    return ' '.join(map(str, values)) + '\n'


def design_text(d):
    exact(d, 'id classification units coverWidth coverDepth config signs lanes assumptions laminatedLinks reinforcementPatches')
    require(type(d['id']) is str and type(d['classification']) is str, 'Missing identity')
    require([d[k] for k in ('units', 'coverWidth', 'coverDepth')] == ['mm', 190, 120],
            'Only the 190 by 120 mm reference architecture is supported')
    c = d['config']
    exact(c, 'q g side qh q2 D0 E0 bs bu lengths third')
    t = c['third']
    exact(t, 'alpha beta F0 lengths branch trim')
    for xy in (c['D0'], c['E0'], t['F0']):
        sequence(xy, 2, -200, 200)  # reference annotations, never a motion input
    exact(d['lanes'], LINKS)
    exact(d['signs'], LINKS)
    require(c['side'] in ('front', 'back'), 'Bad cover side')
    require(all(type(s) is int and s in (-1, 1) for s in
                (c['bs'], c['bu'], t['branch'], *d['signs'].values())), 'Expected fixed branch signs')
    a = d['assumptions']
    fixed = dict(paper=.22, dryFlexureAndGlue=.1, coverComposite=.45, padComposite=.4,
                 gap=4, spineWidth=1.2, spineHeight=3.5, hingeBridge=3., tabLength=10.,
                 notchHalfLength=4., rootTrim=5.5, otherTrim=3., backingPly=.22,
                 dryLaminateAdhesive=.02)
    exact(a, [*fixed, 'bondWidth'])
    for k, v in fixed.items():
        require(number(a[k], 0, 50) == v, 'Unsupported assumption ' + k)
    bond = number(a['bondWidth'], 1, 20)
    trim = number(t['trim'], 1, 9)
    lengths = (55., 55., *sequence(c['lengths'], 4, 12, 115),
               *sequence(t['lengths'], 2, 12, 115))
    feet = (25., 25., number(c['q'], 0, 55), number(c['g'], 0, 120),
            number(c['qh'], 0, 55), number(c['q2'], 0, lengths[2]),
            number(t['alpha'], 0, 1) * lengths[4], number(t['beta'], 0, 1) * lengths[3])
    text = line([int(c['side'] == 'back'), c['bs'], c['bu'], t['branch'], bond, trim])
    text += line(feet) + line(lengths)
    patches = d['reinforcementPatches']
    laminated = d['laminatedLinks']
    require(isinstance(laminated, list) and len(set(laminated)) == len(laminated)
            and set(laminated) <= set(LINKS), 'Unknown or repeated laminate')
    require(type(patches) is dict and set(patches) <= set(laminated), 'Unregistered patch')
    lanes = []
    for k, name in enumerate(LINKS):
        x, y = sequence(d['lanes'][name], 2, 0, 190)
        require(y-x > bond and all(y < l or x > h for l, h in lanes),
                'Require separate lanes wider than the bond')
        lanes.append((x, y))
        start = width = 0
        if name in patches:
            p = patches[name]
            exact(p, 'start width plies base added')
            require((p['plies'],p['base'],p['added']) == (2,.46,.48), 'Unexpected patch stock')
            start = number(p['start'], 1, lengths[k]/2 - .0001)
            width = number(p['width'], .1, y-x)
        text += line([d['signs'][name], int(name in laminated), x, y, start, width])
    return text + line([LINKS.index(k) for k in patches] + [-1]*(8-len(patches)))


def sign(row, col):
    return -1 if (row & col).bit_count() % 2 else 1


def pulse_cases(m):
    for i, key in enumerate(FIELDS + STOPS):
        for value in [-1, 1]:
            v = [0.]*24
            v[i] = m*value
            yield ('single-part' if i < 16 else 'single-stop', key+str(value), v[:16], v[16:], 7)
    for value in [-1, 1]:
        yield 'correlated', 'all'+str(value), [m*value]*16, [m*value]*8, 7
    for row in range(32):
        yield ('balanced', str(row), [m*sign(row, 2*i+1) for i in range(16)],
               [m*sign(row, 35+2*i) for i in range(8)], row)


def job(meta, jig, errors, targets=ZEROS, slip=ZEROS, stock=STOCK):
    # Position inputs contain *errors*, not corrections during motion.
    return meta, (int(jig), *errors, *targets, *slip, *stock)


def historical():
    for m in MAGS:
        for family, label, raw, target, row in pulse_cases(m):
            for jig, lock in ((False, 0.), (True, 0.), (True, .025), (True, .05), (True, .1)):
                meta = dict(magnitude=m, family=family, label=label,
                            mode='jig' if jig else 'fixed', lock=lock)
                yield job(meta, jig, raw, target, [lock*sign(row, 2*i+1) for i in range(8)])


def materials():
    for v in itertools.product((.20,.22,.25), (.07,.10,.13), (.01,.02,.04), (.40,.45,.50,.55)):
        yield job(dict(paper=v[0], flexureAndGlue=v[1], laminateGlue=v[2], cover=v[3]),
                  False, ZEROS*2, stock=v)


def balanced(m, lock):
    # The 16 raw dimensions, eight stop errors and eight independent slips
    # have distinct nonzero columns. 64 rows give every pair all four signs.
    for index in range(64):
        def values(start, end, delta):
            return [delta*sign(index,i) for i in range(start,end)]
        yield job(dict(magnitude=m, lock=lock, row=index), True, values(1,17,m),
                  values(17,25,m), values(25,33,lock))


def drift():
    for m in (.001, .0025, .005, .01, .025, .05, .1):
        for mask in range(256):
            yield job(dict(mm=m, mask=mask), True, ZEROS*2, ZEROS,
                      [m if mask & (1 << i) else -m for i in range(8)])


def custom(plan):
    require(type(plan) is list and 0 < len(plan) <= 20000, 'Expected 1 to 20,000 trials')
    seen = set()
    for spec in plan:
        exact(spec, 'id jig errors stops slip stock')
        key = spec['id']
        require(type(key) is str and 0 < len(key) <= 80 and key not in seen, 'Check trial IDs')
        seen.add(key)
        require(type(spec['jig']) is bool, 'jig must be true or false')
        def vector(name, keys):
            vals = spec[name]
            require(type(vals) is dict and set(vals) <= set(keys), 'Unknown '+name)
            return sequence([vals.get(k, 0.) for k in keys], len(keys))
        require(spec['jig'] or not (spec['stops'] or spec['slip']), 'No fixture in a fixed trial')
        stock = sequence(spec['stock'], 4, .001, 1)
        yield job({'id':key}, spec['jig'], vector('errors', FIELDS), vector('stops', STOPS),
                  vector('slip', FEET), stock)

def matchings(remaining=tuple(range(8))):
    """Every perfect matching on the eight attachment errors, once."""
    if not remaining:
        yield ()
        return
    for i,b in enumerate(remaining[1:],1):
        for tail in matchings(remaining[1:i]+remaining[i+1:]):
            yield ((remaining[0],b),)+tail


def configurations():
    for matching in matchings():
        for signs in itertools.product((1,-1), repeat=4):
            yield [(FEET[a],FEET[b],s) for (a,b),s in zip(matching,signs)]


def rank_pairs(rows):
    """Score the exact 16 compatible sign patterns by bitset intersection."""
    sizes = sorted(set(r['mm'] for r in rows))
    require(sizes == [.001,.0025,.005,.01,.025,.05,.1], 'Wrong drift levels')
    full = (1<<256)-1
    seen = dict.fromkeys(sizes,0)
    passed = seen.copy()
    for row in rows:
        m, k = row['mm'],row['mask']
        require(type(k) is int and 0<=k<256 and not (seen[m]>>k)&1, 'Duplicate or invalid sign vector')
        seen[m] |= 1<<k
        if row['result']['ok']:
            passed[m] |= 1<<k
    require(all(v==full for v in seen.values()), 'Incomplete drift grid')
    bit = {k:sum(1<<i for i in range(256) if i & (1<<j)) for j,k in enumerate(FEET)}
    candidates=[]
    for pairs in configurations():
        group=full
        for a,b,s in pairs:
            opposite=bit[a]^bit[b]
            group &= opposite if s==-1 else full^opposite
        require(group.bit_count()==16, 'Incomplete pairing')
        counts=[(passed[m]&group).bit_count() for m in sizes]
        candidates.append(dict(pairs=pairs,counts=counts))
    candidates.sort(key=lambda x:x['counts'],reverse=True)
    return dict(levelsMm=sizes, patternsPerLevel=16, ranked=candidates,
                basis='Maximize first at the smallest slip, then the next. Training on signs only.')


def countertests(pairs):
    """New settings absent from the ranking grid. Keep individual errors explicit."""
    require(len({x for a,b,_ in pairs for x in (a,b)})==8, 'Invalid pairing')
    for mag in (.01, .0125, .02):
        for delta in (0., .001, .005):
            for base in range(16):
                for skew in range(16 if delta else 1):
                    slip=[0.]*8
                    for i,(a,b,s) in enumerate(pairs):
                        v=mag if base&(1<<i) else -mag
                        slip[FEET.index(a)]=v
                        slip[FEET.index(b)]=s*v+(delta if skew&(1<<i) else -delta)
                    yield job(dict(mm=mag, residual=delta, base=base, skew=skew),True,ZEROS*2,ZEROS,slip)


def sensitivity():
    for magnitude in (.001,.0025,.005,.01,.025,.05,.1,.25,.5,1.):
        for a,b in ((0,1),(2,3),(4,5),(6,7)):
            for u,v in ((1,0),(0,1),(1,1),(1,-1)):
                for s in (-1,1):
                    values=[0.]*8
                    values[a]=u*magnitude*s
                    values[b]=v*magnitude*s
                    yield job(dict(mm=magnitude, first=FEET[a], second=FEET[b],
                                   da=values[a], db=values[b]),True,ZEROS*2,ZEROS,values)
