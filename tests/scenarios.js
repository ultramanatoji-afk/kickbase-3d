(()=>{
 const cases=[];
 function ok(condition,name){
  if(!condition)throw Error(name);
  cases.push(name);
 }
 const b=ballState;
 const original=Math.random;
 try{
  resetMatch();localSide=0;
  ok(runSpeed({ability:{run:100}})>runSpeed({ability:{run:40}}),'ability');
  for(const offset of [0,.55]){
   resetMatch();startPitch();b.phase='pitch';b.vel.set(0,0,-20);
   const now=gameTime();
   startSwing(.55,now-160);updateKickerAnim(now);sampleKickerMotion(now);
   b.pos.copy(kickerMotion.rightFoot);b.pos.x+=offset;b.pos.z+=.1;
   ok(detectPlayerContact(now)&&b.phase==='hit'&&b.contactPart==='RIGHT_FOOT','foot '+offset);
   ok(offset?b.contactQuality<.28:b.contactQuality>.62,offset?'graze':'center');
   ok(!detectPlayerContact(now),'no second contact '+offset);
  }
  resetMatch();
  const r=spawnRunner(basePoints[1].x,basePoints[1].z,1);
  beginRunning();b.passedMinimum=true;b.phase='hit';b.active=true;
  changeRun(1);ok(r.target===3,'advance');
  changeRun(-1);ok(r.target===2,'return');
  const f=fielders[0];
  b.pos.copy(f.model.position);b.pos.y=1;
  Math.random=()=>0;
  updateFielding(.003,1000);
  ok(possession===f&&runningPlay.tagup&&r.mustRetouch===1&&count.outs===1,'fly tag-up');
  checkBase(1,f,r);ok(count.outs===2&&!runners.length,'double play');
  resetMatch();beginRunning();holdBall(f);
  anticipateCovers(f,.004,2000);
  ok(coverAssignments.has(1),'cover');
  const runner=runningPlay.batter;
  runner.base=runner.target=1;runner.model.position.set(basePoints[1].x,0,basePoints[1].z);
  Math.random=()=>.99;
  startRelay(1);
  ok(relay.stage==='cover','throw');
  for(let i=0;i<1500&&relay;i++)updateRelay(1/60,i*1000/60);
  ok(!relay&&possession&&count.outs===0,'safe reception');
  resetMatch();beginRunning();holdBall(f);
  startRunnerThrow();ok(relay.stage==='aim'&&possession===f,'plant');
  for(let i=0;i<30&&relay?.stage==='aim';i++)updateRelay(1/60,gameTime());
  ok(relay.stage==='runner'&&relay.duration>0,'throw to runner');
  resetMatch();beginRunning();holdBall(f);checkBase(1,f,runningPlay.batter);
  ok(count.outs===1,'force out');
  resetMatch();match.inning=7;match.side=1;match.lines[1][6]=0;addRun();updateMatch(1e8);
  ok(match.over&&document.querySelector('#summaryTitle').textContent==='LOSE','winner');
  resetMatch();localSide=0;
 }finally{Math.random=original}
 return cases;
})()
