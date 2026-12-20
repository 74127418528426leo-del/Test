"""A bounded feedback controller. Fixed metrics, input fixtures, seeds and candidate language."""
import json
import re
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
BASE = json.loads((HERE / 'baseline.json').read_text())
CASES = {'Compass': (3, 1239), 'Boat': (7, 124), 'Embrace': (1, 7134)}
ACTIONS = {
    'Compass': 'The woman raises her open brass compass from her chest toward his eyes and tilts the dial to him. The man leans in, points his index finger at the needle and nods. Her palms cup the compass throughout.',
    'Boat': 'Viewed from above, the dark haired man in the stern grips a single wooden oar with both hands, lowers its blade into the sea and pulls it aft, leaving a curved trail of foam. The woman stays seated at the bow, looking back. The boat glides forward.',
    'Embrace': 'She turns to him, raises both arms and settles her hands behind his shoulders. He leans in and closes his arms gently around her waist. Their cheeks meet and they settle into a hug.',
}
FOCUS = {
    'Motion': 'The characters initiate a broad deliberate gesture, carry it through and settle. Only the subjects move, camera locked.',
    'Continuity': 'One smooth continuous gesture, clear silhouettes, gradual movement as the bodies touch, even pacing with gentle deceleration.',
    'Timing': 'An even physical rhythm, smooth acceleration followed by a gradual stop. Hair follows the gesture naturally.',
    'Head tracks': 'Keep both original hairstyles, facial proportions, eye spacing and the two distinct profiles consistent through the turn.',
    'Line stability': 'Crisp straight architectural lines. Rigid solid props retain their geometry as they turn. Precise fingers stay in contact.',
    'Detail': 'Fine clean ink contours on the hair, eyelids and costume trim remain sharply resolved in every frame.',
    'Palette': 'Preserve the reference lighting, original cel shading, stable exposure, exact fabric colors and consistent background landmarks.',
    'Water motion': 'The rigid prow parts the turquoise sea. Small outgoing waves radiate from the blade and reflections break into ripples.',
}
SCHEDULES = [[1., .757, .522, 0.], [1., .79, .56, 0.], [1., .73, .47, 0.]]
EMPTY = {'focus': [], 'schedule': 0}


def baseline():
    return {s: dict(b, config=EMPTY, trial='V4.3', seed=CASES[s][1]) for s, b in BASE.items()}


def propose(best, tried):
    # Re-evaluate the largest remaining deficits after every result. A rejected mutation
    # never becomes the parent. Vary the denoising path when a focus has failed.
    parent = best['config']
    weights = {'Motion': 1.6, 'Head tracks': 1.45, 'Continuity': 1.4, 'Palette': .42,
               'Line stability': 1.2, 'Detail': 1.1}
    def priority(key):
        penalty = sum(key in cfg['focus'] for cfg in tried)
        return (100 - best['metrics'][key]) * weights.get(key, 1.) / (1 + 2 * penalty)
    for focus in sorted(best['metrics'], key=priority, reverse=True):
        keys = list(dict.fromkeys([focus] + parent['focus']))[:2]
        default = 2 if focus in ('Detail', 'Line stability', 'Palette') else 1
        for schedule in ([parent['schedule'], default, 3-default, 0] if not tried
                         else [default, parent['schedule'], 3-default, 0]):
            cfg = {'focus': keys, 'schedule': schedule}
            if cfg not in tried:
                return cfg
    raise ValueError("Search space exhausted")


def plan(state):
    tasks = {}
    for s, b in state['best'].items():
        if state['phase'] == 'search':
            if b['score'] == 100 and not b['flags']:
                continue
            tasks[s] = dict(scene=s, seed=CASES[s][1], config=propose(b, state['tried'][s]))
        elif state['phase'] == 'verify' and b['trial'] != 'V4.3':
            for arm, cfg in [('control', EMPTY), ('challenger', b['config'])]:
                tasks[s+'-'+arm] = dict(scene=s, seed=CASES[s][1]+2026, config=cfg)
    return tasks


def decision(old, new):
    if new['flags']:
        return ', '.join(new['flags'])
    if new['score'] - old['score'] < 1.0:
        return 'gain below 1 point'
    # Never trade away a large amount of actual movement to win on appearance.
    if new['raw']['local_px'] < .7 * old['raw']['local_px']:
        return 'less local action'
    for k in old['metrics']:
        if old['metrics'][k] - new['metrics'][k] > (10 if k in ('Motion', 'Detail', 'Head tracks') else 15):
            return k.lower() + ' regression'
    return 'pass'


def prepare(task):
    scene, cfg, seed = task['scene'], task['config'], task['seed']
    case = CASES[scene][0]
    subprocess.run([sys.executable, 'research_lab/starfall43/action.py', str(case)], check=True)
    meta, script = Path('work/action.json'), Path('work/sample.dgl')
    info = json.loads(meta.read_text())
    prompt = info['prompt']
    if cfg['focus']:
        prompt = 'Precise hand drawn Japanese fantasy anime. ' + ACTIONS[scene] + ' '
        prompt += ' '.join(FOCUS[f] for f in cfg['focus']) + ' One continuous shot. Stationary camera.'
    code = script.read_text()
    old = json.dumps(info['prompt'])
    schedule = json.dumps(SCHEDULES[cfg['schedule']])
    assert code.count(old) == 1 and 'frames = 33' in code
    code = code.replace(old, json.dumps(prompt))
    code, n = re.subn(r'seed = [0-9]+', f'seed = {int(seed)}', code)
    assert n == 1 and code.count(json.dumps(SCHEDULES[0])) == 1
    script.write_text(code.replace(json.dumps(SCHEDULES[0]), schedule))
    meta.write_text(json.dumps(dict(info, **task, prompt=prompt, sigmas=json.loads(schedule)), indent=2))


if __name__ == '__main__':
    task = json.loads(Path('input/state.json').read_text())['tasks'][sys.argv[2]]
    if sys.argv[1] == 'prepare':
        prepare(task)
    elif sys.argv[1] == 'score':
        from measure import measure
        result = measure(task['scene'], Path('work/native.mp4'))
        result.update(task)
        Path('work/result.json').write_text(json.dumps(result, indent=2))
        print(json.dumps(result, indent=2))
    else:
        raise ValueError('Unknown action')
