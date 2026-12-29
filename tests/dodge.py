"""Exercise actual controls, collision segments, fixed ticks and field repair."""
from harness import page,run,browser,pw,json
p=page()
p.set_viewport_size({'width':844,'height':390})
p.click('#titleCpu');p.click('#lineupStart')
scene="""()=>{
 online=null;netMode='cpu';localSide=0;resetMatch();choosingLineup=false;beginRunning();
 const r=runningPlay.batter;
 r.model.position.set(16,0,20);Object.assign(ballState,{phase:'field',passedMinimum:true,active:false});
 updateHud();return r;
}"""
run(p,'('+scene+')();true')
boxes=[p.locator('#'+x+'Btn').bounding_box() for x in ('return','dodge','advance')]
assert all(b and b['height']>=40 and b['y']+b['height']<=391 for b in boxes),boxes
assert boxes[0]['x']<boxes[1]['x']<boxes[2]['x']
p.click('#returnBtn');assert run(p,'forcedRunner(1)===runningPlay.batter')
p.click('#dodgeBtn');assert run(p,'!!runners[0].evade')
p.click('#advanceBtn');assert run(p,'runners[0].target===2')
p.click('#returnBtn');assert run(p,'runners[0].target===1')
print('buttons',boxes)
print(run(p,"""(()=>{
 const scene=SCENE,ok=(v,k)=>{if(!v)throw Error(k)},step=n=>{for(let i=0;i<n;i++)updateRunning(1/60,gameTime())};
 for(const n of [0,2,14,32]){
  const r=scene();ok(dodge()&&!dodge(),'cooldown');step(n);
  const p=r.model.position.clone(),e=r.evade;
  const center=p.clone();center.x-=e.offset*e.x;center.z-=e.offset*e.z;center.y=1.1;
  const a=center.clone(),b=center.clone();a.x-=.12;b.x+=.12;
  const hit=hitRunnerOnSegment(a,b);
  ok(hit===(n!==14)&&count.outs===Number(hit),'timing '+n);
  if(!hit){p.y=1.1;ok(hitRunnerOnSegment(p,p),'body still hittable')}
 }
 let r=scene();dodge();step(31);ok(!dodge(),'repeat');const old=r.model.position.clone();step(1);
 ok(Math.abs(old.distanceTo(r.model.position)-runSpeed(r)/60)<1e-6,'resume');
 step(55);ok(dodge(),'reuse');
 r=scene();r.model.position.set(basePoints[1].x+.1,0,basePoints[1].z);ok(!dodge(),'near base');step(3);ok(r.base===1,'touch');
 r=scene();r.base=1;r.target=2;runningPlay.extra=1;changeRun(-1);ok(r.target===1&&dodge(),'return dodge');step(5);
 for(const stage of ['cover','flight','runner',null]){
  possession=fielders[0];relay=stage?{stage}:null;
  changeRun(1);ok(r.target===2,'advance');changeRun(-1);ok(r.target===1,'return');
 }
 relay=possession=null;runningPlay.resolved=true;updateHud();ok(returnBtn.disabled&&dodgeBtn.disabled,'resolved');
 r=scene();const lead=spawnRunner(20,26,2);runningPlay.prior.push({r:lead,base:2});lead.target=3;
 ok(dodge()&&r.evade&&lead.evade,'two');changeRun(-1);ok(lead.target===2&&r.target===1,'optional return');
 r=scene();localSide=1;relay={stage:'runner',from:fielders[0],t:.3,duration:.5,start:new THREE.Vector3(5,1,20),end:new THREE.Vector3(16,1,20)};
 ballState.pos.set(11.6,1,20);const random=Math.random;Math.random=()=>.1;updateRelay(.01,gameTime());Math.random=random;ok(r.evade,'CPU');
 r=scene();dodge();step(14);const pos=r.model.position.clone(),e=r.evade;
 const end=new THREE.Vector3(pos.x-e.x*e.offset,1.1,pos.z-e.z*e.offset),start=end.clone();start.z-=.2;
 relay={stage:'runner',from:fielders[0],t:0,duration:.01,start,end};updateRelay(.01,gameTime());
 ok(relay?.stage==='recover'&&!count.outs&&runningPlay,'in play');
 for(const [label,expected] of Object.entries({'HR!':'HOME RUN!','2BH!':'2BASE HIT!',K:'OUT!',OUT:'OUT!',SAFE:'SAFE!',FOUL:'FOUL!','ERROR!':'ERROR!','HIT!':'HIT!'})){
  flash(label,true);const el=document.getElementById('resultFlash'),rect=el.getBoundingClientRect();ok(el.textContent===expected&&rect.left>=0&&rect.right<=innerWidth,label);
 }
 return 'collision, cooldown, return, CPU, recovery, labels OK'
})()""".replace('SCENE',scene).replace('returnBtn.disabled&&dodgeBtn.disabled',"document.getElementById('returnBtn').disabled&&document.getElementById('dodgeBtn').disabled")))
g=page()
g.set_viewport_size({"width":844,"height":390});g.click("#titleCpu")
init="""(mode=>{
 online=null;netMode=mode;localSide=mode==='host'?1:0;netSession={room:'dodge',subscriptions:[]};
 openLineup();beginOnline();online.live=true;online.observed=new Map();
 for(const a of teams.flat())a.run=74;
 beginRunning();runningPlay.batter.model.position.set(16,0,20);
 Object.assign(ballState,{phase:'field',active:false,passedMinimum:true});updateHud();return true
})"""
for lag in [0,6,15,34]:
 run(p,init+"('host')");run(g,init+"('guest')")
 g.click('#dodgeBtn')
 event=run(g,'online.link.queue.find(e=>e.kind==="action")')
 assert event['data']['kind']=='dodge'
 response=run(p,'incoming('+json.dumps(event)+');online.link.queue.find(e=>e.kind==="input")')
 assert response['data']['starts']
 trace='''(n=>{for(let i=0;i<n;i++)fixedStep();return [...runners[0].model.position.toArray(),runners[0].evade?.t||0,count.outs]})'''
 a=run(p,trace+'('+str(lag)+')')
 run(g,trace+'('+str(lag)+')')
 run(g,'incoming('+json.dumps(response)+');true')
 b=run(g,trace+'(0)')
 assert max(abs(x-y) for x,y in zip(a,b))<1e-7,(lag,a,b)
 for i in (2,15,32):
  a=run(p,trace+'('+str(i)+')');b=run(g,trace+'('+str(i)+')')
  assert max(abs(x-y) for x,y in zip(a,b))<1e-7,(lag,a,b)
 print('host/guest dodge lag',lag,'ticks OK')
# Same aimed throw for each timing. Host emits a single accepted input.
for x,z,lead,outs in [(25,28,-1,1),(25,28,15,1),(12,30,-1,1),(12,30,15,0),(12,30,1,1)]:
 for player,role in [(p,'host'),(g,'guest')]:
  run(player,init+"('"+role+"')")
  run(player,"""(()=>{
   const f=fielders[0];Object.assign(fieldAbility(f),{arm:74,accuracy:96});
   f.model.position.set(PX,0,PZ);holdBall(f);ballState.pos.copy(handPosition(f));
   startRunnerThrow(runningPlay.batter);
   for(let j=0;j<30&&relay?.stage==='aim';j++)fixedStep();
   if(relay?.stage!=='runner')throw Error('missing release');
   online.link.queue=[];return true
  })()""".replace("PX",str(x)).replace("PZ",str(z)))
 def advance(player,ticks):
  return run(player,"""(n=>{
   for(let i=0;i<n;i++)fixedStep();
   return [count.outs,relay?.stage,runners.length,document.querySelector('#resultFlash.show')?.textContent]
  })("""+str(ticks)+")")
 flight=round(run(p,'relay.duration')*60)
 press=flight-lead if lead>=0 else -1
 print('release ticks',flight,press)
 if press>=0:
  for player in [p,g]:advance(player,press)
  g.click('#dodgeBtn')
  e=run(g,"online.link.queue.find(e=>e.kind==='action')")
  d=run(p,"incoming("+json.dumps(e)+");online.link.queue.find(e=>e.kind==='input')")
  run(g,'incoming('+json.dumps(d)+');true')
 steps=flight+6-max(0,press)
 a=advance(p,steps);b=advance(g,steps)
 assert a==b and a[0]==outs and a[2]==1-outs,(press,a,b)
 assert a[3]==('OUT!' if outs else None),a
 print('aimed throw',press,a)
browser.close();pw.stop()
