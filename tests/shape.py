"""Measure actual fielding trajectories and render selected frames for review."""
from harness import page,run,browser,pw
import os
p=page()
p.set_viewport_size({'width':720,'height':900})
run(p,"document.querySelector('#titleCpu').click();document.querySelector('#lineupStart').click();resize();window.at=performance.now();Object.defineProperty(performance,'now',{value:()=>window.at})")
for name in ['center','gap','slow','fly','wall','roof','miss','loaded']:
 run(p,"""(()=>{
  resetMatch();beginRunning();const b=ballState;window.mode='%s';
  for(const a of teams.flat())Object.assign(a,{run:85,catch:90});
  if(mode==='loaded'){clearRunners();for(let j=1;j<4;j++)spawnRunner(basePoints[j].x,basePoints[j].z,j);beginRunning()}
  b.active=true;b.phase='hit';b.fairLocked=true;b.contactZ=4;b.groundTouched=true;
  b.pos.set(16,.42,5);b.vel.set(0,0,23);
  if(mode==='gap')b.vel.x=6;
  if(mode==='slow')b.vel.z=6;
  if(mode==='fly'||mode==='roof'){b.groundTouched=false;b.vel.set(1,mode==='roof'?30:13,17)}
  if(mode==='wall'){b.passedMinimum=true;b.pos.set(1,1,24);b.vel.set(-20,0,10)}
  window.missed=false;Math.random=()=>mode==='miss'&&!missed?.999:.01;
  lastRole='kicker';setView('defense');cameraTransition=null;window.dist=100;window.maxMoving=0;window.turns=0;window.shapeRoles=[];window.lastDir=[];
  window.tick=0;window.initial=null;window.covered=false;
 })()"""%name)
 for stop in [5,20,40,320]:
  result=run(p,"""(()=>{
   const b=ballState;
   while(tick<%d&&b.active){
    const prev=fielders.map(f=>f.model.position.clone());
    window.at+=1000/60;simulate(1/60,at);tick++;
    missed||=b.fieldMissUntil.some(t=>t>0);
    if(fieldChaser&&shapeRoles.at(-1)!==fieldChaser.name)shapeRoles.push(fieldChaser.name);
    const supp=coverPlan?.support;
    if(supp){
     if(supp.f===fieldChaser||[...coverAssignments.values()].includes(supp.f))throw Error('overlapping role');
     covered=true;
    }
    let moving=0;
    for(const [i,f] of fielders.entries()){
     const q=f.model.position,v=q.clone().sub(prev[i]);
     if(v.length()>.001){
      moving++;v.normalize();
      if(lastDir[i]&&v.dot(lastDir[i])<-.5)turns++;
      lastDir[i]=v;
     }
     for(let j=0;j<i;j++)dist=Math.min(dist,navDistance(q,fielders[j].model.position));
    }
    if(tick===5)initial=moving;
    maxMoving=Math.max(maxMoving,moving);
    if(moving>2+coverAssignments.size)throw Error('swarm');
   }
   updateHud();renderer.render(scene,camera);
   return {initial,maxMoving,dist,turns,shapeRoles,covered,missed,walls:b.wallHits,roof:b.ceilingHits,tick}
  })()"""%stop)
  if os.getenv('SHOTS') and name in ['center','gap','fly','loaded'] and stop<320:
   p.locator('#stage').screenshot(path='/tmp/'+name+str(stop)+'.png')
 print(name,result)
 assert result['dist']>=.8 and result['shapeRoles']
 if name!='loaded':assert result['initial']<=3
 if name in ('center','gap','slow','fly','loaded'):assert result['turns']==0 and len(result['shapeRoles'])==1
 if name=='miss':assert result['missed']
 if name=='wall':assert result['walls']
 if name=='roof':assert result['roof']
 if name=='slow':assert not result['covered']
browser.close()
pw.stop()
