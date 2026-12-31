"""Unopposed deliveries. Use real release, substeps, floor impacts and zone call."""
from harness import page,run,browser,pw
import json,sys,subprocess,statistics,collections
for ref in sys.argv[1:] or ['current']:
 p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
 rows=run(p,"""(()=>{
 netMode='cpu';localSide=1;resetMatch();choosingLineup=false;
 const rows=[],save=detectPlayerContact,call=classifyPitch;let zone;
 classifyPitch=(sample=ballState)=>{zone={n:sample.bounces,x:sample.pos.x};return call(sample)};
 detectPlayerContact=()=>false;
 try{
 for(const rating of [42,57,74,83,98])for(const percent of [70,90,110,130,150,165,180])
 for(const aim of [-4,0,4])for(let seed0=0;seed0<10;seed0++){
  let straight;
  for(const spin of [0,-1,1]){
   window.seed=(seed0+21)*2654435761>>>0;
   const a=fieldAbility(fielders[0]);
   Object.assign(a,{pitch:rating,slider:rating,shoot:rating,control:74});
   speedSlider.value=percent;aimSlider.value=aim;selectSpin(spin);
   const b=ballState;
   b.active=false;nextPitchAt=0;startPitch();
   const t=windupStart+28000/60;
   updatePitcherAnim(t);updateBall(1/60,t);
   if(b.phase!=='pitch')throw Error('no release');
   const pos=b.pos.toArray(),speed=-b.vel.z;
   for(let k=1;b.phase==='pitch'&&k<=500;k++)updateBall(1/60,t+k*1000/60);
   if(!b.pendingCall)throw Error('zone');
   if(!spin)straight=zone.x;
   const predicted=typeof previewPitch==='function'?previewPitch(a,percent,aim,spin):null;
   rows.push({rating,percent,aim,seed0,spin,speed,pos,t:b.age,n:zone.n,short:+(zone.n<3),strike:+(b.pendingCall[0]==='STRIKE'),curve:Math.abs(zone.x-straight),predicted});
  }
 }
 }finally{detectPlayerContact=save;classifyPitch=call}
 return rows
})()""")
 with open('/tmp/pitch-'+ref+'.json','w') as f:json.dump(rows,f)
 print(ref,rows[0]['pos'])
 for s in sorted(set(r['percent'] for r in rows)):
  g=[r for r in rows if s==r['percent']]
  print(s,collections.Counter(x['n'] for x in g),*[round(statistics.mean(x[k] for x in g if k!='curve' or x['spin']),3) for k in ['t','n','short','strike','curve']])
 if ref=='current':
  assert all(x['predicted']['min']<=x['n']<=x['predicted']['max'] for x in rows)
  assert all(not x['strike'] for x in rows if x['short'])
  assert all(any(x['strike'] and x['percent']==180 and x['rating']==a for x in rows) for a in {r['rating'] for r in rows})
  assert any(x['short'] and x['percent']==180 for x in rows)
  assert not any(x['short'] and x['percent']<=130 for x in rows)
  for rating in {r['rating'] for r in rows}:
   for spin in [-1,1]:
    curves=[statistics.mean(r['curve'] for r in rows if r['rating']==rating and r['percent']==s and r['spin']==spin) for s in [70,130,180]]
    assert curves[0]>curves[1]>curves[2]
 p.close()
browser.close();pw.stop()
