(()=>{
 const [power,contact,run,from,n,plan]=CONFIG,rows=[];
 let t=10000+from*1e6,rec,runner,pa;
 const clock=performance.now,credit=nextBatter,catchBall=holdBall,base=checkBase,orig=beginRunning;
 performance.now=()=>t;
 nextBatter=(hit,kind)=>{pa=hit?kind==='HOME RUN'?'HR':kind==='2BH'?'2BH':'H':kind==='K'||kind==='BB'?kind:kind==='ERROR'?'E':runningPlay?.tagup?'fly':'ground';credit(hit,kind)};
 beginRunning=()=>{
  orig();runner=runningPlay.batter;
  const v=ballState.vel;
  rec={origin:ballState.pos.toArray(),range:0,kick:t,v:v.length(),vz:v.z,vy:v.y,x:v.x,eta:Math.hypot(runner.model.position.x-basePoints[1].x,runner.model.position.z-basePoints[1].z)/runSpeed(runner)};
 };
 holdBall=(f,...args)=>{if(rec&&rec.caught==null){rec.caught=t;rec.fielder=fielders.indexOf(f);rec.z=ballState.pos.z}return catchBall(f,...args)};
 checkBase=(b,...args)=>{if(b===1&&rec)rec.base??=t;return base(b,...args)};
 try{
  online=null;netMode='cpu';localSide=0;choosingLineup=false;
  for(let i=from;i<from+n;i++){
   t=10000+i*1e6;window.seed=2245;resetMatch();choosingLineup=false;
   Object.assign(batterAbility(),{power,contact,run});
   for(let f of fielders)Object.assign(fieldAbility(f),{run:74,catch:74,accuracy:83,arm:74,pitch:83,control:91,slider:74,shoot:74});
   pa=null;
   let j=0,swings=0,misses=0;
   while(!pa&&j<32){
    runner=rec=null;t+=10000;nextPitchAt=0;
    window.seed=(Math.imul(i+1,2654435761)+j*56743)>>>0;
    const rnd=()=>Math.random(),spin=(i+j)%3-1,speed=plan?(plan==="mix"?(count.balls>=2?120:count.strikes===2?165:[90,120,150][(i+j)%3]):+plan):[90,115,145][(Math.floor(i/3)+j)%3];
    const aim=(rnd()-.5)*11,offset=(rnd()-.5)*1.7,trigger=5.25+(rnd()+rnd()-1)*2.3;
    if(plan)fieldAbility(fielders[0]).pitch=[57,74,83,98][i%4];
    const lift=i%3===0?rnd()*.93:0;
    aimSlider.value=aim;speedSlider.value=speed;selectSpin(spin);
    kicker.position.x=KICKER.x=BATTER_CENTER;
    startPitch();j++;
    let k=0;
    for(;k<4800;k++){
     if(['pitch','through'].includes(ballState.phase)&&ballState.pos.z<=(plan?5.25+(trigger-5.25)*Math.abs(ballState.vel.z)/17:trigger)&&!ballState.swingAttempted){
      const x=ballState.pos.x;
      if(x>strikeLeft-.5&&x<strikeRight+.5){
       KICKER.x=kicker.position.x=Math.min(BATTER_CENTER+5,Math.max(x+offset,BATTER_CENTER-5));startSwing(lift,t);swings++;
      }
     }
     t+=1000/60;simulate(1/60,t);
     if(rec){
      if(!rec.caught&&ballState.phase==='hit')rec.range=Math.max(rec.range,Math.hypot(ballState.pos.x-rec.origin[0],ballState.pos.z-rec.origin[2]));
      if(fielders.some(f=>Math.hypot(f.model.position.x-f.x,f.model.position.z-f.z)>.03))rec.motion??=t;
      rec.q??=ballState.contactQuality;
      if(runningPlay?.error)rec.miss=true;
      const first=fielders[1].model.position;
      if(Math.hypot(first.x-basePoints[1].x,first.z-basePoints[1].z)<.1)rec.cover??=t;
      if(Math.hypot(runner.model.position.x-KICKER.x,runner.model.position.z-KICKER.z)>.001)rec.start??=t;
      if(fieldChaser)rec.chase??=t;
      if(ballState.passedMinimum)rec.red??=t;
      if(runner.base>=1)rec.arrive??=t;
      if(relay?.stage==='flight'&&relay.b===1)rec.release??=t;
     }
     if(!runningPlay&&!ballState.active)break;
    }
    if(k===4800)throw Error('timeout '+[i,j,ballState.phase]);
    if(ballState.reason==="空振り"||ballState.reason==="三振アウト"&&ballState.swingAttempted)misses++;
    if(pa)rows.push({swings,misses,i,pa,j,spin,speed,trigger,offset,aim,lift,...rec});
   }
   if(!pa)throw Error('unfinished '+i);
  }
  return rows;
 }finally{nextBatter=credit;holdBall=catchBall;checkBase=base;beginRunning=orig;performance.now=clock}
})()
