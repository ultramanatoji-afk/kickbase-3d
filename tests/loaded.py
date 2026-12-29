from harness import page,run,browser,pw
p=page()
print(run(p,"""(()=>{
 netMode='guest';localSide=1;netSession={room:'bases',subscriptions:[]};
 const summary=[];
 for(const ms of [1000/60,1000/30,25]){
  openLineup();beginOnline();online.live=true;
  for(let i=1;i<=3;i++)spawnRunner(basePoints[i].x,basePoints[i].z,i);
  beginRunning();ballState.phase='field';ballState.passedMinimum=true;
  holdBall(fielders[0]);anticipateCovers(possession,STEP/1000,gameTime());
  if(coverAssignments.size!==4||new Set(coverAssignments.values()).size!==4)throw Error('cover');
  let last,peak=0,frames=0;
  renderer.render=()=>{
   const positions=runners.map(r=>r.model.position.clone());
   if(last)for(let i=0;i<4;i++){
    const v=positions[i].distanceTo(last[i])*1000/ms;
    if(v>runSpeed(runners[i])+.001)throw Error('speed');
    peak=Math.max(v,peak)
   }
   last=positions;frames++;
  };
  for(let f=0;f<Math.round(900/ms);f++){
   online.clock.step(ms,()=>{
    sampleDisplay(online);
    online.time+=STEP;
    anticipateCovers(possession,STEP/1000,gameTime());
    updateRunning(STEP/1000,gameTime());
   });renderOnline(online);
  }
  if(!runners.every(r=>runnerMoving(r)))throw Error('runner stalled');
  online.seed=1972;
  startRelay(2);
  relay.receiver.model.position.set(relay.p.x,0,relay.p.z);
  for(let i=0;i<30&&relay.stage==='cover';i++)updateRelay(STEP/1000,gameTime()+i*STEP);
  if(!relay.miss||relay.stage!=='flight')throw Error('miss');
  ballState.pos.copy(relay.start);
  for(let i=0;i<2400&&relay;i++)updateRelay(STEP/1000,gameTime()+i*STEP);
  if(relay||!possession)throw Error('recovery');
  summary.push({frames,peak})
 }
 return summary
})()"""))
browser.close()
pw.stop()
