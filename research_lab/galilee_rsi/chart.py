"""Render measured points only. The elapsed axis includes time spent in the queue."""
from datetime import datetime, timezone
from statistics import mean

COLORS = ['#efb15a', '#57c1fa', '#c69afa']
GREEN = '#51edd0'
PALE = '#a9bfd5'


def clock(sec):
    mins = max(sec, 0)//60
    return f'{mins//60}h {mins%60:02}m' if mins >= 60 else f'{mins}m'


def stamp(t):
    return datetime.fromtimestamp(t, timezone.utc).strftime('%d %b %Y · %H:%M UTC')


def chart(st):
    rows = st['rounds']
    last = rows[-1]
    score = last['score']
    base = rows[0]['score']
    gain = (score/base-1)*100
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="800" height="570" viewBox="0 0 800 570">',
           '<title>Starfall CPU search, best eligible fixture scores over elapsed time</title>',
           '<rect width="800" height="570" rx="24" fill="#0c192b"/>',
           '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#f2f8ff">']
    def label(x,y,txt,size=19,fill='#edf6ff',align='start',w=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" text-anchor="{align}" font-weight="{w}">{txt}</text>')
    def line(x1,y1,x2,y2,color,width=1.5):
        svg.append(f'<path d="M{x1} {y1} L{x2} {y2}" fill="none" stroke="{color}" stroke-width="{width}"/>')
    label(36,43,'GALILEE   /   CPU LAB',22,GREEN,w=700)
    label(765,43,'STARFALL    •    RSI',18,PALE,'end')
    for x, k, v in [(36,'Test score',f'{score:.2f} / 100'),(333,'Relative gain',f'{gain:+.2f}%'),(586,'Elapsed',clock(last['elapsed']))]:
        label(x,90,k,21,PALE)
        label(x,134,v,35,w=700)
    line(36,161,764,161,'#2a435b')
    label(36,200,'Best on search seeds',23,w=700)
    label(765,200,'Time since baseline',19,PALE,'end')
    span = max(1,last['elapsed'])
    for tick in [0,25,50,75,100]:
        y = 460 - tick*2.25
        label(72,y+7,tick,18,PALE,'end')
        line(88,y,742,y,'#28415a')
    for t in ([0,1/3,2/3,1] if span >= 180 else [0]):
        label(89+650*t,495,clock(round(t*span)),18,PALE,'middle')
    for j, name in enumerate([*st['best'], 'Mean']):
        color = (COLORS+[GREEN])[j]
        prev = None
        for row in rows:
            v = row['score'] if name=='Mean' else row['scores'][name]
            x, y = 89+650*row['elapsed']/span, 460-2.25*v
            if prev is not None:
                line(*prev,x,y,color,4 if name=='Mean' else 2)
            svg.append(f'<circle cx="{x}" cy="{y}" r="{6 if name=="Mean" else 5}" fill="{color}" stroke="#0c192b" stroke-width="1.4"/>')
            prev=x,y
        x=38+j*191
        line(x,536,x+26,536,color,5)
        label(x+36,543,name,20)
    return '\n'.join(svg+['</g></svg>'])


def publish(st, out, repo, run, sha):
    rows = st['rounds']
    last, start = rows[-1], rows[0]
    base = start['score']
    best = st['best']
    scene_names = list(best)
    step = last['index']
    status = (f'Search batch {step+1} of 3 queued or running' if st['phase']=='search' else
              'Checking winners on a second seed' if st['phase']=='verify' else st['reason'])
    name = f'chart-{step}.svg'
    (out/name).write_text(chart(st))
    root = f'https://github.com/{repo}'
    url = f'{root}/actions/runs/{run}'
    panel = f'{root}/tree/galilee-rsi-{run}'
    lines = [
        '# Galilee · Starfall CPU lab', f'**{status}**',
        f'[Open live jobs and videos]({url}) · [Test definitions]({root}/tree/{sha}/research_lab/galilee_rsi) · [Raw results](state.json)',
        f'![Score history by elapsed time]({name})',
        f'Updated {stamp(last["stamp"])}. Elapsed time includes queues. Refresh after each batch. Live job status takes precedence if a run stops.',
        '## Measured progress',
        'Relative gain compares the best search mean with V4.3. A score of 100 means all automated targets were reached. Acting, anatomy, identity and contact still need visual inspection.',
    ]
    def table(headers, data):
        body = [headers,['---']*len(headers),*data]
        lines.append('\n'.join('| '+' | '.join(map(str, row))+' |' for row in body))
    table(['Stage', 'Elapsed', 'Score', 'Points', 'Gain'], [
        [r['phase'].title() if r['phase']!='search' else f"Search {r['index']}", clock(r['elapsed']),
         f"{r['score']:.2f}", f"{r['score']-base:+.2f}", f"{100*(r['score']/base-1):+.2f}%"] for r in rows])
    if st['tasks']:
        lines.append('**Next tests**')
        lines.append('\n'.join(f"- {ident} · " + (' + '.join(t['config']['focus']) or 'V4.3 control') +
                        f" · seed {t['seed']}" for ident,t in st['tasks'].items()))
    lines.append('## Search results')
    table(['Scene','V4.3','Best','Gain','Candidate'], [
        [s,f"{start['scores'][s]:.2f}", f"{b['score']:.2f}", f"{100*(b['score']/start['scores'][s]-1):+.1f}%", b['trial']]
        for s,b in best.items()])
    lines.append('Scores below are instrument readings on the selected clips. Head tracking measures local point stability. Water motion measures regional flow. Both can miss visible mistakes.')
    keys = list(dict.fromkeys(k for b in best.values() for k in b['metrics']))
    table(['Test', *scene_names], [[k, *[f"{b['metrics'][k]:.1f}" if k in b['metrics'] else '—'
                                         for b in best.values()]] for k in keys])
    for s,b in best.items():
        if b['flags']:
            lines.append(f"**{s} warning** · "+', '.join(b['flags'])+'. The original remains until a candidate clears the guardrails.')
    lines.append('## Independent seed check')
    if st['verified']:
        pairs = {r['id']:r for r in st['results']}
        def value(s,arm):
            return pairs[s+'-'+arm].get('score','—')
        table(['Scene','Control','Candidate','Verdict'], [
            [s,value(s,'control'),value(s,'challenger'),v] for s,v in st['verified'].items()])
        kept = mean(b['score'] if st['verified'].get(s)=='pass' else start['scores'][s] for s,b in best.items())
        lines.append(f'After discarding unconfirmed changes, the selected settings score **{kept:.2f}/100** on the original seeds ({100*(kept/base-1):+.2f}%). A single paired check cannot establish general quality.')
    else:
        lines.append('No confirmed improvement yet. Only settings that also beat V4.3 on a new seed earn a pass.')
    if st['results']:
        lines.append('## Every attempt')
        table(['Video artifact', 'Seed','Score','Decision'], [
            [r['trial'], r['seed'], r.get('score','—'), r['verdict']] for r in st['results']])
        lines.append('Missing results count as failures. The chart retains earlier best scores when an attempt fails or regresses.')
    lines += ['## How to read this run',
              f'Began {stamp(st["start"])} · [Original renders]({root}/actions/runs/50598818388) · [Source]({root}/commit/{sha})',
              'The lab tunes prompts and sampling schedules with fixed FastWan weights. It can run three search batches and one paired verification batch. It stops sooner on repeated batch failures. No paid inference or chat session is required.',
              f'Open [Actions]({url}) to inspect logs, cancel an active run or download the native three-second MP4 artifacts while available (14 days, sign-in may be required). The report preserves measurements and configurations.']
    (out/'README.md').write_text('\n\n'.join(lines)+'\n')
    (out/'summary.md').write_text(f'### [Open the Galilee progress chart]({panel})\n\n{status} · Search score {last["score"]:.2f}/100 · {clock(last["elapsed"])} elapsed\n')
