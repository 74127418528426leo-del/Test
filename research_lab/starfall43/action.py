from pathlib import Path
import sys,subprocess,json,re
cases=[
(19,2468,'The man turns toward the woman, wraps his arms around her shoulders and hugs her. She leans into his chest and hugs him back. Their long hair follows the turn.'),
(19,7134,'The woman turns to the man and throws her arms around his neck. He bends down to embrace her, closing his eyes with a smile.'),
(6,7254,'She snaps the brass compass lid shut with her thumb, then raises her gaze and smiles at the man. He nods in reply.'),
(6,1239,'The woman lifts the open gold compass up to show it to the man. He leans down, looks inside, points at the needle and speaks.'),
(15,592,'The woman sprints forward with long powerful alternating strides, arms pumping. The man races after her, cape streaming behind him. Their feet push off the polished floor. Side tracking shot.'),
(10,6145,'The man rows with both hands pulling the wooden oar through the water, his torso leans back. The blade rises trailing drops and leaves a swirling wake. The woman turns to look back at him.'),
(19,3058,'The man turns his head, smiling down at the woman. She looks up at him. They turn their bodies to face each other, smiling as he gently touches her cheek with his hand.'),
(10,124,'The rower drives the oar blade through the water, pulls the handle towards his chest, lifts the blade and swings it forward. The boat surges ahead, water splashes and ripples spread.')]
idx=int(sys.argv[1])
shot,seed,action=cases[idx]
subprocess.run([sys.executable,'research_lab/starfall60/build.py','prepare',str(shot)],check=True)
p=Path('work/sample.dgl')
m=json.loads(Path('work/meta.json').read_text())
prompt=action+' Fluid Japanese 2D fantasy anime action, precise hand drawn lines, natural weight and follow-through, expressive faces, consistent clothes and anatomy, one continuous shot. '+('Steady camera.' if shot!=15 else '')
line=f'    context = encode_prompt(text, {json.dumps(prompt)}, width = {m["W"]}, height = {m["H"]})'
s=re.sub(r'^    context = encode_prompt.*$',lambda _:line,p.read_text(),flags=re.M)
assert line in s and 'frames = 33' in s
p.write_text(re.sub(r'seed = \d+',f'seed = {seed}',s))
Path('work/action.json').write_text(json.dumps(dict(case=idx,reference=shot+1,seed=seed,prompt=prompt,**m)))
