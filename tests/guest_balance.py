"""Alternate versions, rendering a live grounder on a guest or host over 48 ticks."""
from harness import page,run,browser,pw
import subprocess
import os
baseline=os.environ.get('BASELINE','1be8167')
role=os.getenv('BENCH_ROLE','guest')
assert role in ('guest','host')
for version in [baseline,'current','current',baseline,baseline,'current']*int(os.environ.get('REPEATS','1')):
 source=None if version=='current' else subprocess.check_output(['git','show',version+':index.html']).decode()
 p=page(source=source)
 data=run(p,"""(async()=>{
  netMode='ROLE';netSession={room:'bench',subscriptions:[],established:true};localSide=1;
  document.getElementById('titleScreen').hidden=true;openLineup();beginOnline();resize();
  for(const player of teams.flat())Object.assign(player,{catch:96,arm:90,accuracy:96,run:82});
  online.link.lastRx=performance.now();online.live=true;online.seed=1;online.observed=new Map();
  beginRunning();const b=ballState;
  b.phase='hit';b.active=true;b.pos.set(16.01,.42,5);b.vel.set(0,0,23);
  b.groundTouched=true;b.fairLocked=true;b.contactZ=4;
  lastRole='pitcher';setView('defense');cameraTransition=null;
  const frames=[];let prev=0;
  for(let i=-12;i<48;i++){
   const now=await new Promise(requestAnimationFrame);
   if(i>=0){
    online.fresh=online.confirmed=now;frames.push(now-prev);pump(now,STEP);updateFrameHud(gameTime());
    renderOnline(online);
   }else renderer.render(scene,camera);
   prev=now;
  }
  const mean=frames.reduce((x,y)=>x+y)/frames.length;
  return {ticks:online.tick,heap:performance.memory?.usedJSHeapSize,mean,fps:1000/mean,p95:frames.sort((a,b)=>a-b)[45],width:canvas.width,height:canvas.height}
 })()""".replace("ROLE",role))
 assert data["ticks"]==48, data
 if os.getenv('MEASURE_RETAINED'):
  # This collection is outside the timed render, including the final frame.
  session=p.context.new_cdp_session(p)
  session.send('HeapProfiler.collectGarbage')
  data['live']=session.send('Runtime.getHeapUsage')['usedSize']
  session.detach()
 print(version,data)
 p.close()
browser.close()
pw.stop()
