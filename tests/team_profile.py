"""Alternate versions, rendering a live grounder on a guest over 48 ticks."""
from harness import page,run,browser,pw
import subprocess,sys
base=sys.argv[1] if len(sys.argv)>1 else 'ece6653'
for version in [base,'current','current',base,base,'current']:
 source=None if version=='current' else subprocess.check_output(['git','show',version+':index.html']).decode()
 p=page(source=source)
 data=run(p,"""(async()=>{
  netMode='guest';netSession={room:'bench',subscriptions:[]};localSide=1;
  openLineup();beginOnline();resize();
  for(const player of teams.flat())Object.assign(player,{catch:96,arm:90,accuracy:96,run:82});
  online.live=true;online.seed=1;online.observed=new Map();
  beginRunning();const b=ballState;
  b.phase='hit';b.active=true;b.pos.set(16.01,.42,5);b.vel.set(0,0,23);
  b.groundTouched=true;b.fairLocked=true;b.contactZ=4;
  lastRole='pitcher';setView('defense');cameraTransition=null;
  const frames=[];let prev=0;
  for(let i=-12;i<48;i++){
   const now=await new Promise(requestAnimationFrame);
   if(i>=0){
    frames.push(now-prev);sampleDisplay(online);fixedStep();updateFrameHud(gameTime());
    renderOnline(online);
   }else renderer.render(scene,camera);
   prev=now;
  }
  const mean=frames.reduce((x,y)=>x+y)/frames.length;
  return {drawCalls:renderer.info.render.calls,triangles:renderer.info.render.triangles,heap:performance.memory?.usedJSHeapSize,mean,fps:1000/mean,p95:frames.sort((a,b)=>a-b)[45],width:canvas.width,height:canvas.height}
 })()""")
 print(version,data)
 p.close()
browser.close()
pw.stop()
