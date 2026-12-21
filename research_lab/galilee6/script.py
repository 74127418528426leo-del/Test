"""Build immutable three-step and coarse first-pass programs from one source."""
import json
from pathlib import Path
import sys
import worker

W=Path('work')
CUES={
'Boat':[
 'From overhead, the seated man in dark clothes at the rear of the boat drives the wooden paddle through the turquoise water. His two hands stay wrapped around the shaft. A curling wake streams aft. The woman in white stays seated in front.',
 'The man at lower left draws his paddle towards his hip. His shoulders pull back, the blade comes clear, water drips from it. His passenger turns to watch. The pointed wooden bow glides steadily across the submerged ruins.',
 'One deliberate rowing stroke. The rear passenger reaches forward and pulls. The rigid oar blade leaves a small fan of spray. The woman ahead keeps her hand on the gunwale, her hair streaming behind her.',
 'The dark-haired man nearest the camera plants his blade beside the boat, bends his elbows, pulls the water backwards and lifts the blade. The seated woman faces the bow. Fixed view of the sunken city through clear water.',
 'A wooden skiff advances over submerged columns. At the stern a man rows with a single long oar. Both hands stay together on the handle as the blade leaves a widening eddy. The woman turns her head.'],
'Compass':[
 'The woman lifts the open brass compass from below her chest to eye level, then turns the dial toward her companion. He bends down and points just above the needle. Their eyes follow the moving compass.',
 'She turns her shoulders to the right and extends both hands to show the round compass. He steps closer and leans his head over the dial. The hinged brass lid stays open.',
 'The man reaches out while she presents the open compass on her palm. His fingertip traces a short arc around the gold rim. She raises her eyes and smiles at him.',
 'She rotates the brass compass on her palm and raises it right up to the man. He bends toward her and points out the direction. A broad smooth gesture with a gentle stop.',
 'Her arms extend across the table with the compass resting firmly in her hands. He leans forward to inspect the dial and looks up at her in surprise.'],
'Embrace':[
 'The woman pivots toward the man. He opens his arms as she reaches around his shoulders. They lean gently into a hug, her cheek against his jacket, arms resting naturally.',
 'He turns to her, inclining his head. She steps into his open arms, rests her head against his shoulder. His hands settle on her back. Hair follows the turn and settles slowly.',
 'She reaches around his neck, he circles her waist with his arms. The two figures meet in a gentle embrace. Their profiles stay distinct as they close their eyes.',
 'She turns and nestles against his chest. He folds both arms around her shoulders. They hold the embrace, her long hair slowly settling in the breeze.',
 'Both turn toward each other. She raises her arms and leans into him. He wraps one arm around her waist, the other around her shoulders. They settle cheek to cheek.']}
LOOK={'Boat':'Dark blue clothing on the man, white dress on the woman. Straight wooden gunwales, one unbroken paddle shaft, teal reflected light.',
      'Compass':'Original eye color, consistent faces and hands, a circular compass and clear gold rim. Stable market lanterns.',
      'Embrace':'The original dark jacket, white silk sleeves and white flower hairpin. Distinct profiles and unbroken balcony railing.'}
END=' Continuous hand-drawn cel animation. Fixed camera. Same two people and setting throughout.'


def build(code,info,scene,cue,preview):
    if cue==-1:
        assert not preview
        return code,info
    desc=CUES[scene][cue]+END
    old=json.dumps(info['prompt'])
    assert code.count(old)==1
    code=code.replace(old,json.dumps(desc))
    info=dict(info,prompt=desc)
    if preview:
        assert code.count('[1.0, 0.757, 0.522, 0.0]')==1
        return code.replace('[1.0, 0.757, 0.522, 0.0]','[1.0, 0.0]'),dict(info,sigmas=[1.,0.])
    # Only switch conditioning for the last model evaluation. No changes to decoded pixels.
    final=desc+' '+LOOK[scene]+' Fine sharp ink contours, stable shapes and even exposure.'
    line=next(l for l in code.splitlines() if 'context = encode_prompt' in l)
    last=line.replace('context = ','look_context = ').replace(json.dumps(desc),json.dumps(final))
    a='    conditioned = predictor(model, context)'
    assert code.count(a)==1 and code.count('predict = conditioned')==1
    code=code.replace(a,a+'\n'+last+'\n    detail = predictor(model, look_context)\n'
                         '    staged = switch_predictor(conditioned, detail, after_steps = 2)')
    return code.replace('predict = conditioned','predict = staged'),dict(info,final_prompt=final)


def prepare(task,mode):
    worker.prepare(task)
    code=(W/'sample.dgl').read_text()
    meta=json.loads((W/'action.json').read_text())
    assert meta['seed']==task['seed'] and task['cfg']['alpha']==0 and 'frames = 33' in code
    if mode=='scout':
        for i,cue in enumerate(task['pool']):
            d,_=build(code,meta,task['scene'],cue,True)
            (W/f'draft{i}.dgl').write_text(d)
    else:
        choice=json.loads((W/'selection.json').read_text())['choice'] if task['pool'] else task['choice']
        d,m=build(code,meta,task['scene'],choice,False)
        (W/'sample.dgl').write_text(d)
        (W/'action.json').write_text(json.dumps(m,indent=2))


if __name__=='__main__':
    t=json.loads(Path('input/state.json').read_text())['tasks'][sys.argv[2]]
    prepare(t,sys.argv[1])
