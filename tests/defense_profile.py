"""Fixed-step defense workload, no rendering. Compare to the prior defense commit."""
from harness import browser,pw,page,run
import subprocess
for version in ['ece6653','current','current','ece6653']:
 source=None if version=='current' else subprocess.check_output(['git','show',version+':index.html']).decode()
 p=page(source=source)
 print(version,run(p,"""(()=>{
  netMode='host';netSession={room:'bench',subscriptions:[]};localSide=0;
  openLineup();beginOnline();
  for(const player of teams.flat())Object.assign(player,{catch:96,arm:90,accuracy:96,run:82});
  let calls=0;
  if(typeof planIntercept==='function'){
   const choose=planIntercept;planIntercept=t=>{calls++;choose(t)};
  }
  const costs=[];let events=0,bytes=0,ticks=0;
  for(let j=0;j<33;j++){
   clearRunners();resetBall();initEngine();online.live=true;online.seed=1;
   beginRunning();const b=ballState;
   b.phase='hit';b.active=true;b.pos.set(16.01,.42,5);b.vel.set(0,0,[6,17,23][j%3]);
   b.groundTouched=true;b.fairLocked=true;b.contactZ=4;
   for(let i=0;i<300&&b.active;i++){
    const t=performance.now();fixedStep();
    if(j>=3)costs.push(performance.now()-t);
    ticks++;
   }
   events+=online.link.id;
   bytes+=new TextEncoder().encode(JSON.stringify(online.link.queue)).length;
  }
  costs.sort((a,b)=>a-b);
  return {ticks,calls,events,bytes,mean:costs.reduce((a,b)=>a+b)/costs.length,p95:costs[Math.floor(costs.length*.95)],max:costs.at(-1)}
 })()"""))
 p.close()
browser.close()
pw.stop()
