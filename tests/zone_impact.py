"""Matched trajectories from v4.6.0 and the checkout, including the floor and spin."""
from harness import browser, page, run, pw
import json,sys,subprocess
for ref in sys.argv[1:] or ['current']:
 p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
 result=run(p,"""(()=>{
 const revised=typeof advancePitch==='function';
 const samples=[],timings=[],contact='Crocsに接触';
 const spins=[-1,0,1];
 const u={pitch:91,control:100,slider:83,shoot:83};
 const b={pos:new THREE.Vector3(),vel:new THREE.Vector3()};
 const groups={};
 const start=performance.now();
 for(let pass=0;pass<4;pass++)for(const speed of [70,90,110,125,140,165,180]){
  const t=performance.now();
  for(const spin of spins)for(let k=-80;k<=80;k++){
   const aim=k/10;
   b.pos.set(16.00882421869309,1.5469704497592587,32.22720015187173);
   Object.assign(b,{phase:'pitch',bounces:0,pitchSpin:curveStrength(u,spin),spinContactTime:0,pendingCall:null});
   launchPitch(b,u,speed,aim,spin,0);
   let x,n,y;
   while(b.pos.z>strikeZ-1.6){
    const pre=b.pos.z,px=b.pos.x,py=b.pos.y,before=b.bounces,dy=(b.vel.y-GRAV/300)/300;
    if(revised)advancePitch(b,1/300);
    else{
     b.spinContactTime+=1/300;
     integrateBallFlight(b,1/300);
     if(b.phase==='pitch'&&b.pos.z<=strikeZ){
      ballState.bounces=b.bounces;ballState.pos.copy(b.pos);
      b.pendingCall=classifyPitch();
      b.phase='through';
     }
    }
    if(pre>strikeZ&&b.pos.z<=strikeZ){
     const f=(pre-strikeZ)/(pre-b.pos.z);
     x=px+f*(b.pos.x-px);y=Math.max(.42,py+f*dy);n=y>.42000001?before:b.bounces;
    }
   }
   if(pass)continue;
   const g=groups[speed]??={total:0,strike:0,touch:0,partial:0,partialStrike:0};
   const distance=Math.abs(x-strikeCenter)-5;
   g.total++;g.strike+=+(b.pendingCall[0]==='STRIKE');g.touch+=+(b.pendingCall[1]===contact);
   if(n>=3&&distance>0&&distance<=.42){
    g.partial++;
    if(b.pendingCall[0]==='STRIKE'){
     g.partialStrike++;
     if(samples.length<4)samples.push([speed,aim,spin,x,y,n]);
    }
   }
  }
  if(pass)timings.push((performance.now()-t)/483);
 }
 return {groups,samples,msPerFlight:timings,wall:performance.now()-start};
})()""")
 if ref=='current':
  assert all(r['total']==483 for r in result['groups'].values())
  assert any(r['partialStrike'] for r in result['groups'].values())
  assert any(r['touch'] for r in result['groups'].values())
 print(ref,json.dumps(result))
 p.close()
browser.close()
pw.stop()
