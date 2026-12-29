(mode,name,events,delay=0)=>{
 online=null;netMode=mode;localSide=mode==='guest'?1:0;
 netSession={room:'defense',subscriptions:[]};
 openLineup();
 if(mode==='cpu'){choosingLineup=false;Math.random=()=>name==='miss'?.001:.3;}
 else{beginOnline();online.live=true;online.seed=name==='miss'?1972:1;online.observed=new Map();}
 for(const a of teams.flat())Object.assign(a,{catch:96,arm:90,accuracy:96,run:82});
 const b=ballState,P=fielders[0],first=fielders[1],x=P.x,dt=1/60;
 const base=(f,i,dx=0,dz=0)=>f.model.position.set(basePoints[i].x+dx,0,basePoints[i].z+dz);
 const ok=(yes,why)=>{if(!yes)throw Error(mode+'/'+name+': '+why+' '+fieldKey()+' '+b.reason)};
 const spawn=i=>spawnRunner(basePoints[i].x,basePoints[i].z,i);
 if(name==='loaded')for(let i=1;i<=3;i++)spawn(i);
 if(name==='double'||name==='wall')spawn(1);
 beginRunning();
 const batter=runningPlay.batter;
 const now=gameTime();
 if(mode==='cpu')Object.defineProperty(performance,'now',{configurable:true,value:()=>window.cpuTime});window.cpuTime=now;
 b.active=true;b.phase='hit';b.fairLocked=true;b.hitStartAge=0;b.contactZ=4;
 b.groundTouched=name!=='fly';b.passedMinimum=false;
 b.pos.set(x,.42,5);b.vel.set(0,0,23);
 if(name==='fly'){b.pos.set(x,5,26);b.vel.set(0,0,13);b.passedMinimum=true;}
 if(name==='weak')b.vel.z=6;
 if(name==='short'){b.vel.z=.4;P.model.position.set(x,0,5);}
 if(name==='loaded')b.vel.z=17;
 if(name==='gap')b.vel.x=6;
 if(name==='rebound'){b.passedMinimum=true;b.pos.set(1,1,24);b.vel.set(-20,0,10);}
 if(name==='roof'){b.groundTouched=false;b.vel.set(1,30,17);}
 if(name==='drop'){for(const a of teams.flat())a.catch=40;if(online)online.seed=1969;else Math.random=()=>.999;}
 if(name==='offAxis'){b.pos.x=4;b.vel.z=19;}
 if(name==='pitcherCover'){
  base(P,1,.25);first.model.position.set(13,0,26);
  holdBall(first);b.passedMinimum=true;b.pos.copy(handPosition(first));
  anticipateCovers(first,dt,now);ok(coverAssignments.get(1)===P,'pitcher cover');
  startRelay(1);
 }
 if(['carry','wall','tag','lead','nearCover','miss','double','late','direct','closeDirect'].includes(name)){
  holdBall(P);b.passedMinimum=true;
  if(name==='carry')base(P,1,.4);
  if(name==='wall'||name==='double')base(P,2,-.45);
  if(name==='tag'){
   batter.base=1;batter.target=2;base(batter,1,3,1);base(P,1,4.3,1);
  }
  if(name==='lead'||name==='nearCover'||name==='miss'||name==='double'){
   base(first,1,name==='lead'?3.8:1.8);
   coverAssignments.set(1,first);
  }
  if(name==='late'){base(batter,1,0,-.25);ok(!defensiveChoice(P),'late throw');}
  if(name==='direct'||name==='closeDirect'){P.model.position.set(name==='direct'?6:7,0,12);ok(defensiveChoice(P)?.stage==='runner','direct choice');}
  b.pos.copy(handPosition(P));
  if(name==='miss'||['lead','nearCover'].includes(name)&&mode!=='cpu')startRelay(1);
  if(['direct','closeDirect'].includes(name)&&mode!=='cpu')startRunnerThrow();
 }
 let moved=false,early=false,lead=false,miss=false,stage='',previous=null;
 const trace=[],roles=[],steps=[];
 for(let i=1;i<=480;i++){
  if(name==='double'&&count.outs===1&&possession&&!relay&&mode!=='cpu')startRelay(1);
  if(mode==='cpu'){window.cpuTime=now+i*1000/60;simulate(dt,window.cpuTime);}
  else{
   fixedStep();
   if(mode==='guest')for(const e of events)if(e.tick+delay===i)incoming(e);
  }
  if(fieldChaser&&fieldChaser!==previous){roles.push(fieldChaser.name);previous=fieldChaser;}
  if(!b.passedMinimum&&b.active){
   ok(!possession&&!count.outs,'premature touch');
   moved ||= P.model.position.z<P.z-.02;
   early ||= coverAssignments.size>0;
  }
  if(relay?.stage==='flight'){
   lead ||= navDistance(relay.receiver.model.position,relay.p)>.1;
   miss ||= relay.miss;
  }
  if(relay&&stage!==relay.stage){stage=relay.stage;steps.push(stage);}
  if(name==='loaded'&&i===3)ok(coverAssignments.size===4&&new Set(coverAssignments.values()).size===4&&![...coverAssignments.values()].includes(fieldChaser),'role conflict');
  trace.push([fieldKey(),...runners.flatMap(r=>[r.model.position.x,r.model.position.z]),...fielders.flatMap(f=>[f.model.position.x,f.model.position.z]),...b.pos.toArray()]);
  if((name==='loaded'||name==='offAxis')&&i===30)break;
  if(name==='short'&&!b.active)break;
  if(['gap','rebound','roof','drop'].includes(name)&&(possession||i===120))break;
  if(['fly','ground','weak'].includes(name)&&possession)break;
  if(name==='miss'&&miss&&possession&&!relay)break;
  if(name==='late'&&i===12)break;
  if(count.outs===(name==='double'?2:1))break;
 }
 if(['ground','fly','weak'].includes(name)){
  ok(possession===P,'pitcher catch');
  ok(roles[0]==='P'&&roles.length===1,'unstable assignment');
  if(name==='fly')ok(count.outs===1,'fly out');
  else ok(moved&&early,'no movement before red');
 }
 if(name==='drop')ok(b.fieldMissUntil.some(t=>t>0),'expected missed catch');
 if(name==='offAxis')ok(fieldChaser!==P&&roles[0]==='1B','closest fielder');
 if(name==='short')ok(count.outs===1&&!b.passedMinimum&&b.reason.includes('最低ライン'),'short hit');
 if(name==='carry'||name==='wall')ok(steps.includes('carry')&&count.outs===1&&b.reason.includes('フォース'),'base touch');
 if(name==='tag')ok(steps.includes('tag')&&count.outs===1&&b.reason.includes('タッチ'),'tag');
 if(name==='pitcherCover')ok(possession===P&&count.outs===1,'pitcher received');
 if(name==='lead')ok(lead&&count.outs===1,'early throw');
 if(name==='miss')ok(miss&&possession&&!relay&&steps.includes('recover'),'recovery');
 if(name==='double')ok(count.outs===2,'double play');
 if(name==='nearCover')ok(steps.includes('flight')&&count.outs===1,'near cover');
 if(name==='closeDirect')ok(count.outs===1&&b.reason.includes(mode==='cpu'?'タッチアウト':'命中'),'close play');
 if(name==='direct')ok(count.outs===1&&b.reason.includes('命中'),'runner throw');
 if(name==='late')ok(!relay&&count.outs===0,'unnecessary throw');
 return {trace,steps,roles,events:online?.link.queue||[],corrections:online?.link.stats.corrections};
}
