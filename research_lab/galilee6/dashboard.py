"""Small-screen chart with a distinct provisional series and raw evidence links."""
from datetime import datetime, timezone
from html import escape
from policy import BASE, average
from rank import CAL

INK='#eff6ff'
MUTED='#b7cbdf'
TEAL='#56eed7'
GOLD='#ffbf6d'


def svg(rows,version=6):
    latest=rows[-1]
    score=latest['confirmed']
    gain=100*(score/average(BASE)-1)
    out=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 640 440" width="640" height="440" role="img">',
         '<title>Confirmed score and provisional search score over time</title>',
         '<rect width="640" height="440" fill="#0b182a" rx="18"/>',
         '<g font-family="system-ui, sans-serif">']
    def label(x,y,value,size=17,c=MUTED,bold=400,anchor="start"):
        out.append(f'<text x="{x}" y="{y}" fill="{c}" font-size="{size}" font-weight="{bold}" text-anchor="{anchor}">{escape(str(value))}</text>')
    label(26,35,f'GALILEE   /   {version:02}',19,TEAL,700)
    label(612,35,f'Checkpoint {latest["stage"]}',18,MUTED,500,'end')
    for x,a,b in [(26,'Confirmed',f'{score:.2f} / 100'),(248,'Gain',f'{gain:+.2f}%'),(444,'At checkpoint',f'{latest["elapsed"]//60} min')]:
        label(x,79,a)
        label(x,116,b,29,INK,700)
    label(26,164,'Confirmed',18,TEAL,650)
    label(178,164,'Provisional best',18,GOLD,650)
    def y(v):
        return round(348-1.52*v,2)
    for n in [0,25,50,75,100]:
        label(53,y(n)+6,n,15,MUTED,400,'end')
        out.append(f'<path d="M68 {y(n)} H592" stroke="#30455e"/>')
    points=[68+round(514*r['elapsed']/max(1,latest['elapsed'])) for r in rows]
    for field,color,radius in [('search',GOLD,7),('confirmed',TEAL,4)]:
        pairs=[(x,y(r[field])) for r,x in zip(rows,points)]
        coords=' '.join(f'{x},{v}' for x,v in pairs)
        out.append(f'<polyline fill="none" points="{coords}" stroke="{color}" stroke-width="{radius-1}"/>')
        for x,v in pairs:
            out.append(f'<circle cx="{x}" cy="{v}" r="{radius}" fill="{color}"/>')
    label(68,377,'Start',16,MUTED,400,'middle')
    if len(rows)>1:
        label(592,377,f'{latest["elapsed"]//60} min',16,MUTED,400,'end')
    label(26,416,'  ·  '.join(f'{s} {v:.2f}' for s,v in latest['scores'].items()),18,INK,600)
    return ''.join(out)+'</g></svg>'


def publish(st,out,repo,rid,sha):
    github=f'https://github.com/{repo}'
    url=github+'/tree/galilee6-progress-'+rid
    run=github+'/actions/runs/'+rid
    src=github+'/tree/'+sha+'/research_lab/galilee6'
    last=st['timeline'][-1]
    chart=f'chart-{last["stage"]}.svg'
    version=7 if 'studio' in st else 6
    (out/chart).write_text(svg(st['timeline'],version))
    dt=datetime.fromtimestamp(last['time'],timezone.utc).strftime('%d %b %Y at %H:%M UTC')
    status={'diagnostic':'Checking the rejected Compass preview','search':'Testing motion options',
            'verify':'Checking finalists against fresh controls','done':st['reason']}[st['phase']]
    tasks=', '.join(st['tasks'])
    md=[f'# Galilee {version} · Starfall',f'**{status}**',f'[Live jobs and clips]({run}) · [Method]({src}) · [Raw results](state.json)',
        f'![Score and elapsed time](./{chart})',
        f'Updated {dt}. The chart changes after each batch. Open live jobs for the running clock and any errors.',
        f'Next jobs in this plan — {tasks}' if tasks else 'This run has ended.',
        '## Scene results',
        'The confirmed mean uses the original seeds. A candidate only replaces its reference after beating a new matched control. '
        'The orange line tracks provisional search results, including any that later fail verification.']
    table=['| Scene | Start | Search | Verification |','|---|---:|---:|---|']
    for s,b in BASE.items():
        status=st['verified'].get(s,'Pending' if s in st['winners'] else '—')
        table.append(f'| {s} | {b["score"]:.2f} | {st["leaders"][s]["score"]:.2f} | {status} |')
    md+=['\n'.join(table),'Compass started with a weak local motion warning. Every new candidate must pass that check.',
         '## Render log']
    if st['attempts']:
        table=['| Artifact | Drafts | Score | Decision |','|---|---:|---:|---|']
        for r in st['attempts']:
            n=len(r.get('selection',{}).get('drafts',[]))
            v=f'{r["native"]["score"]:.2f}' if 'native' in r else '—'
            table.append(f'| {r["tag"]} | {n} | {v} | {r["verdict"]} |')
        md.append('\n'.join(table))
    else:
        md.append('No new renders have been scored yet.')
    wins=sum(CAL[s]['action_cos']>CAL[s]['shuffle']['action_cos'] for s in BASE)
    md+=['## How to read this test',
        f'V-JEPA 2 favored correct order over shuffled frames on {wins}/3 references. A frozen image can be predictable. '
        'Separate tests check movement, repeated frames, blur, head tracking, cuts and local action.',
        'Scores summarize automated checks. They cannot certify visual perfection. The three-second clips use 33 generated frames at 11 fps. '
        'Review the native clips in the matching run artifacts before judging the faces, contact or water.',
        'The test stops after at most two searches and one verification batch. Rejected configurations and incomplete jobs earn no gain.']
    if version==7:
        estimates=['| Render | Predicted px | Actual px | Error px |','|---|---:|---:|---:|']
        checks=['| Render | Original test | Added visual checks |','|---|---|---|']
        for r in st['attempts']:
            if 'native' in r:
                if 'motionError' in r:
                    estimates.append(f'| {r["tag"]} | {r["task"]["forecast"]["predicted"]:.3f} | {r["native"]["raw"]["local_px"]:.3f} | {r["motionError"]:.3f} |')
                checks.append(f'| {r["tag"]} | {r.get("benchmark",r["verdict"])} | {", ".join(r["warnings"]) or "No warnings"} |')
        for k,t in st['tasks'].items():
            if 'forecast' in t:
                estimates.append(f'| {k} · stage {last["stage"]+1} | {t["forecast"]["predicted"]:.3f} | Pending | — |')
        parts=['## Motion forecasts','\n'.join(estimates),
               'Predictions use 5–6 archived clips per scene plus completed search attempts. They estimate local movement on a 288-pixel-wide grid. No points are awarded for predictions.',
               '## Physical interaction checks','\n'.join(checks) if len(checks)>2 else 'Waiting for native frames.',
               'The controller looks for gold across a face, a growing prop, a paddle near the bow, obstructed water and overlapping head tracks. Warnings veto a candidate. Human review is still needed.']
        md[4:4]=parts
    if st.get('diagnostic'):
        md.insert(2,'One full render checks whether the early preview underestimated movement. This diagnostic cannot change the confirmed score.')
    if 'lookahead' in st:
        plan=st['lookahead']
        fo=plan['forecast']
        obs=plan.get('observed')
        parts=['## Motion forecast',
            f'**{fo["scene"]} · draft {fo["cue"]+1}**  ·  {fo["preview"]:.3f} px in the preview · **{fo["middle"]:.3f} px predicted** · {fo["floor"]:.2f} px required.',
            f'The observed scaling factors give {fo["low"]:.3f}–{fo["high"]:.3f} px. This range comes from four examples and has no guaranteed coverage.',
            'The prediction covers local movement only. It cannot establish hand contact, object shape or overall quality.',
            f'Reused {plan["cached"]} saved previews. One previously unrendered option gets a full test. A pass triggers a matched comparison on a fresh seed.']
        if obs:
            parts.append(f'**Measured {obs["actual"]:.3f} px** · absolute prediction error {obs["absoluteError"]:.3f} px.')
        if last['stage']>0:
            parts.append('[Original forecast](https://github.com/'+repo+'/actions/runs/'+rid+') · See galilee6-plan-0 for the record made before rendering.')
        md[4:4]=parts
    md.insert(3,'[Latest live measurements](https://github.com/'+repo+'/blob/galilee6-live/live.json)')
    (out/'README.md').write_text('\n\n'.join(md)+'\n')
    return url
