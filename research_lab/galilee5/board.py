"""Only actual measurements enter the chart. Uncompleted and rejected jobs stay visible."""
from datetime import datetime,timezone
from statistics import mean
from policy import BASE, FIT, MAX_SEARCH, average

MINT='#65edd0'
BLUE='#8abfff'
GOLD='#ffc080'
SOFT='#a9bfd9'
WHITE='#eff6ff'


def elapsed(seconds):
    m=seconds//60
    return f'{m//60}h {m%60:02d}m' if m>=60 else f'{m}m'


def svg(st):
    r=st['timeline'][-1]
    base=average(BASE)
    buf=['<svg xmlns="http://www.w3.org/2000/svg" width="820" height="620" viewBox="0 0 820 620">',
         '<title>Galilee benchmark results by completed stage</title>',
         '<rect width="820" height="620" rx="28" fill="#0b182c"/>',
         '<g font-family="DejaVu Sans,Arial,sans-serif">']
    def text(x,y,t,size=20,c=WHITE,a='start',b=400):
        buf.append(f'<text x="{x}" y="{y}" fill="{c}" text-anchor="{a}" font-weight="{b}" font-size="{size}">{t}</text>')
    def line(x,y,x2,y2,c='#304864',w=1):
        buf.append(f'<path d="M{x} {y}L{x2} {y2}" stroke="{c}" stroke-width="{w}" fill="none"/>')
    text(36,47,'GALILEE  5    /    CPU LAB',22,MINT,b=700)
    text(782,47,'STAGE  '+str(r['stage']),20,SOFT,'end')
    for x,l,v in [(36,'Confirmed',f'{r["confirmed"]:.2f} / 100'),
                  (335,'Relative gain',f'{100*(r["confirmed"]/base-1):+.2f}%'),(605,'Elapsed',elapsed(r['elapsed']))]:
        text(x,96,l,21,SOFT)
        text(x,139,v,35,b=700)
    line(36,168,784,168)
    text(36,210,'Scores by completed stage',24,b=700)
    text(780,210,f'Best in search   {r["search"]:.2f}',20,BLUE,'end')
    def Y(n):
        return 489-n*2.43
    for val in [0,25,50,75,100]:
        y=Y(val)
        text(72,y+6,val,18,SOFT,'end')
        line(88,y,774,y)
    def X(n):
        return 119+124*n
    for field,color,radius in [('search',BLUE,9),('confirmed',MINT,5)]:
        prev=None
        for row in st['timeline']:
            i=row['stage']
            x,y=X(i),Y(row[field])
            if prev:
                line(*prev,x,y,color,3)
            buf.append(f'<circle cx="{x}" cy="{y}" r="{radius}" fill="{color}"/>')
            prev=x,y
    for row in st['timeline']:
        n=row['stage']
        label='Start' if n==0 else ('Check' if row['phase']=='verify' else 'Test '+str(n))
        text(X(n),521,label,17,SOFT,'middle')
        values=[q['native']['score'] for q in st['attempts'] if q['stage']==n and 'native' in q]
        for j,v in enumerate(values):
            x=X(n)+(j-(len(values)-1)/2)*12
            buf.append(f'<circle cx="{x}" cy="{Y(v)}" r="4.5" fill="{GOLD}" stroke="#0b182c"/>')
    for x,c,lab in [(40,GOLD,'Every render'),(310,BLUE,'Search best'),(565,MINT,'Confirmed')]:
        line(x,574,x+31,574,c,5)
        text(x+43,581,lab,21)
    return '\n'.join(buf+['</g></svg>'])


def publish(st,out,repo,run,sha):
    tl=st['timeline']
    r=tl[-1]
    stage=r['stage']
    root='https://github.com/'+repo
    url=f'{root}/tree/galilee5-progress-{run}'
    jobs=f'{root}/actions/runs/{run}'
    base=average(BASE)
    status = (f'Search batch {stage+1} of {MAX_SEARCH} scheduled' if st['phase']=='search'
              else 'Paired verification scheduled' if st['phase']=='verify' else st['reason'])
    stamp=datetime.fromtimestamp(r['time'],timezone.utc).strftime('%d %b %Y · %H:%M UTC')
    file=f'chart-{stage}.svg'
    (out/file).write_text(svg(st))
    p=['# Galilee 5 · Starfall',f'**{status}** · [Live jobs and video artifacts]({jobs})',
       f'![CPU benchmark with all measured attempts]({file})',
       f'Checkpoint {stamp}. Refresh after each batch. Elapsed time includes queues through this checkpoint. Check Actions for current job status, cancellations and failures.',
       '## What changed',
       f'[Decoder training]({root}/actions/runs/50673003747) changed **{FIT["changed_weights"]:,} weights** in the final Wan decoder convolution. Reconstruction improved **{FIT["gain_db"]:+.3f} dB** across seven held-out examples. This measures pixel fidelity only.',
       f'[Visual checks]({root}/actions/runs/50673270216) combine motion tests with independent CLIP readings on the scene, action and tracked head regions. These checks can miss contact, body and identity mistakes. Inspect the videos before drawing conclusions about animation.',
       '## Video quality',
       'The reference is the previous verified selection. Search gains stay provisional until a new seed beats a matching control. The percentage is relative to the original three-scene mean.']
    def table(header,rows):
        p.append('\n'.join('| '+' | '.join(str(v) for v in line)+' |' for line in [header,['---']*len(header)]+rows))
    table(['Stage','Time','Search','Confirmed','Gain'],[
        ['Start' if not t['stage'] else ('Check' if t['phase']=='verify' else t['stage']),
         elapsed(t['elapsed']),f"{t['search']:.2f}",f"{t['confirmed']:.2f}",f"{100*(t['confirmed']/base-1):+.2f}%"] for t in tl])
    table(['Scene','Start','Best','New seed'],[
        [s,f"{b['score']:.2f}",f"{st['leaders'][s]['score']:.2f}",st['verified'].get(s,'pending' if s in st['winners'] and st['phase']!='done' else '—')] for s,b in BASE.items()])
    if st['tasks']:
        p.append('## Next tests')
        table(['Scene','Seed','Weight scale','Guidance boost'],[
            [s,t['seed'],t['cfg']['alpha'],t['cfg']['guidance']] for s,t in st['tasks'].items()])
    if st['attempts']:
        p.append('## Every attempt')
        table(['Artifact','Score','Stock','Decision'],[
            [a['tag'],a.get('native',{}).get('score','—'),a.get('stock',{}).get('score','—'),a['verdict']] for a in st['attempts']])
        p.append('Stock uses the same diffusion latent with the unmodified decoder. A missing score never counts as an improvement. The paired seed and the original search seed serve different purposes.')
        p.append('## Visual evidence')
        table(['Attempt','Action margin','Head similarity','Local motion'],[
            [a['tag'],round(a['native']['vision']['action_margin'],2),round(a['native']['vision']['head_similarity'],3),round(a['native']['raw']['local_px'],2)] for a in st['attempts'] if 'native' in a])
    p.extend(['## Evidence and limits',
              f'[Method and saved weights]({root}/tree/{sha}/research_lab/galilee5) · [Full data](state.json) · [Previous benchmark]({root}/tree/galilee-rsi-50629441096)',
              'The policy learns from rejected trials. It stops after four search batches, three consecutive batches without gains or two batches without valid data. Any surviving changes face a final paired test unless the run failed. The charts update automatically while jobs run.',
              'Download the native MP4 and stock comparison from Actions within 14 days. Full clips are 33 frames at 11 fps with no replacements or interpolation. A score of 100 would only mean the automated targets were met.'])
    (out/'README.md').write_text('\n\n'.join(p)+'\n')
    return url
