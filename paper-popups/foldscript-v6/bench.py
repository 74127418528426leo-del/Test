"""Assembly order, force calibration and post-release observations for V6 coupons."""
from common import *
from functools import lru_cache
import shoe

# Dependencies include the two areas covered by the permanent keeper.
# Each operation is a real action. Fixture is removed exactly once.
STEPS={
'stock':('gauge','','Measure printed scale, web, stock, cured stacks and cutting kerf.'),
'cut':('knife','stock','Cut the inside window first, then the shoe perimeter. Keep both return bends intact.'),
'rails':('knife','stock','Cut the two rails, stops, and transparent keeper. Deburr contact edges.'),
'strip':('knife','stock','Cut both reinforcement layers per root from the fitted model. Check support to every edge.'),
'hinge':('bond','cut strip','Bond only the hinge tab to the shoe and cure it. Leave the sole dry.'),
'locate':('jig','hinge rails','Dry-fit the actual roots in the closed reference. Transfer the two shoe edges.'),
'seat':('bond','locate','With release film at the shoulders, butt the two stops against the shoe. Bond stops to the cover and cure.'),
'guide':('bond','locate','Bond only the two guide rails to the cover. Clear the spring turns. Cure.'),
'island':('bond','seat guide','Keep the shoe seated. Displace and bond only the central island. Hold for full cure.'),
'clear':('gauge','island','Before covering, inspect the window and verify the 0.10 mm pull path with the seat reference retained.'),
'keeper':('bond','clear','Bond the keeper to the rail tops only. Verify overhead clearance after cure.'),
'release':('jig','keeper','Remove reference, release film, cauls, shims and all external restraints. No refitting.'),
'return':('gauge','release','Record as-released position. Pull away from the stop and release. Record return, damage and drift.'),
'cycle':('gauge','return','Stop on catch, lift or damage. Record both directions and repeated-cycle drift.')}
def plan(extra=()):
    ids=list(STEPS)
    dependencies={n:set(info[1].split()) for n,info in STEPS.items()}
    for a,b in extra:
        require(a in STEPS and b in STEPS,'Unknown operation')
        dependencies[b].add(a)
    @lru_cache(None)
    def search(done,last):
        if len(done)==len(ids):return (0,(),1)
        ways=0;best=(999,())
        for n in ids:
            if n in done or not dependencies[n]<=done:continue
            tool=STEPS[n][0]
            switches,order,count=search(done|{n},tool)
            ways+=count
            best=min(best,(switches+int(last!='' and last!=tool),(n,)+order))
        return *best,ways
    cost,order,n=search(frozenset(),'')
    require(n>0,'Cyclic precedence or blocked access')
    return dict(sequence=[dict(id=k,tool=STEPS[k][0],after=sorted(dependencies[k]),action=STEPS[k][2]) for k in order],
                toolChanges=cost,legalOrders=n,scope='Explicit access rules only. Tool clearance and cure times need bench checks.')

def template(model):
    def trial(i,part):
        return dict(builder=None,build=None,foot=part,webMm=None,stockMm=None,grain=None,adhesive=None,
          humidityPct=None,print50Mm=None,offsetMm=None,uncertaintyMm=None,fixtureRemoved=None,
          forceLoop=[dict(travelMm=t,loadingN=None,unloadingN=None) for t in (0.025,0.05,0.075,0.1)],
          cycles=[dict(index=n,stopShiftMm=None,returnErrorMm=None,catch=None,lift=None,tear=None)
                  for n in range(26)])
    return dict(model=fingerprint(model),unit='mm,N',calibration=[trial(0,k) for k in 'AB'],
                validation=[trial(1,k) for k in 'AB'])

def evaluate(model,data):
    # The file is a report of observations. Provenance cannot be established by JSON.
    exact(data,'model unit calibration validation')
    require(data['model']==fingerprint(model) and data['unit']=='mm,N','Wrong source or units')
    s=model['shoe'];ref=template(model)['calibration'][0]
    reports=[];used=set();people=set();issues=[];training={}
    for step in ['calibration','validation']:
        pair=data[step]
        require(type(pair)==list and len(pair)==2 and [r['foot'] for r in pair]==['A','B'],'Expected A then B')
        ids=set();builders=set()
        for i,r in enumerate(pair):
            exact(r,set(ref));foot=r['foot']
            require(r['fixtureRemoved'] is True,'Release fixture before measuring')
            for k in ('builder','build','grain','adhesive'):
                require(type(r[k])==str and 1<=len(r[k].strip())<=120,'Missing '+k)
            ids.add(r['build'].strip().casefold());builders.add(r['builder'].strip().casefold())
            def flag(tag):
                issues.append(step+'/'+foot+'/'+tag)
            u=number(r['uncertaintyMm'],1e-7,1)
            for key,target,lim in [('webMm',s['web'],s['webError']),('stockMm',s['thickness'],.01),
               ('print50Mm',50,.10),('offsetMm',0,s['islandError'])]:
                if abs(number(r[key],-1,80)-target)+u>lim+1e-10:flag(key)
            number(r['humidityPct'],0,100)
            require(len(r['forceLoop'])==4,'Four off-seat pairs required')
            forces=[];drag=[];x=[]
            for a,b in zip(r['forceLoop'],ref['forceLoop']):
                exact(a,set(b))
                require(a['travelMm']==b['travelMm'],'Wrong displacement')
                x.append(a['travelMm'])
                hi=number(a['loadingN'],-1,2);lo=number(a['unloadingN'],-1,2)
                if hi<lo:flag('inverted-loop')
                forces.append(.5*(hi+lo));drag.append(.5*(hi-lo))
            mx=sum(x)/4;my=sum(forces)/4
            slope=sum((q-mx)*(w-my) for q,w in zip(x,forces))/sum((q-mx)**2 for q in x)
            intercept=my-slope*mx
            if slope<=0:flag('no-restoring-stiffness')
            outward=max(q*s['directions'][i] for q in model['loadModel']['axialBoundsN'][i])
            reserve=intercept-max(0,max(drag))-outward*s['loadFactor']
            if reserve<=0:flag('insufficient-return-force')
            if step=='calibration':training[foot]=[slope,intercept]
            k0,b0=training[foot]
            error=max(abs(k0*t+b0-f) for t,f in zip(x,forces))
            if error>s['drag']:flag('force-model-mismatch')
            require(len(r['cycles'])==26,'Initial reading plus 25 cycles per foot')
            worst=0.
            for n,c in enumerate(r['cycles']):
                exact(c,set(ref['cycles'][0]))
                require(type(c['index'])==int and c['index']==n,'Out of sequence')
                for k in ['catch','lift','tear']:
                    require(type(c[k])==bool,'Missing damage observation')
                    if c[k]:flag(k+'-'+str(n))
                dt=abs(number(c['stopShiftMm'],-10,10))+u
                e=abs(number(c['returnErrorMm'],-10,10))+u
                if dt>s['stopError']:flag('stop-'+str(n))
                if e>shoe.variation(s,model['loadModel']['axialBoundsN'])['footBoundsMm'][i]:flag('return-'+str(n))
                worst=max(worst,e)
            reports.append(dict(group=step,foot=foot,slopeNPerMm=slope,interceptN=intercept,
               peakDragN=max(drag),reserveN=reserve,forceErrorN=error,worstReturnWithUncertaintyMm=worst))
        require(len(ids)==len(builders)==1 and not ids&used and not builders&people,
            'Use a distinct assembly and builder for the second pair')
        used.update(ids);people.update(builders)
    # Correct only the trial law, leave the source and acceptance limits unchanged.
    # Use the first assembly only. The other pair stays unseen by the search.
    measured=reports[:2]
    observed=min(q['slopeNPerMm'] for q in measured)
    adverse=max(q['peakDragN'] for q in measured)
    recalc=dict(status='blocked')
    if observed>0 and adverse>=0 and not any(tag.startswith('calibration/') and
            tag.split('/')[-1] in ('inverted-loop','stockMm','print50Mm','webMm') for tag in issues):
        # In-plane blade response scales approximately as web^3, with all else fixed.
        fitted=dict(s,E=s['E']*observed/shoe.stiffness(s),drag=adverse)
        if 10<=fitted['E']<=50000 and adverse<=1:
            start=model.get('printed',{}).get('reinforcementPatches',{}).get('RF',{}).get('start')
            if start is not None:
                proposal=shoe.optimize(fitted,model['loadModel']['axialBoundsN'],start)
                recalc=dict(status='hypothesis-only',fitSource='calibration',candidate=proposal['candidate'],
                         eligible=proposal['eligible'],screened=proposal['screened'],
                         limits='Equivalent lower stiffness for return only. Recheck high stiffness, drift, contact and strength on fresh coupons.')
    return dict(source=data['model'],measurements=fingerprint(data),fits=reports,flags=issues,repair=recalc,
        status='review-required',release=False,certified=False,
        limits='User-entered paired force loops. No independent attestation, creep forecast, seat stiffness or card certification.')
