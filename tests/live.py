"""Opt-in real RTDB + RTC. The test controls availability and the simulation clock."""
from harness import page,run,browser,pw,json
import time
h,g=page(False),page(False)
def exchange(route,label,action,drop=False):
 for x in [h,g]:run(x,f"window.direct={str(route=='rtc').lower()}")
 before=run(g,'online.link.rx')
 run(h,action+";true")
 goal=run(h,'online.link.id')
 assert goal>before,label
 if drop:
  # Consume a send attempt while neither path is available; leave pending for retry.
  run(h,'online.link.packet(performance.now());true')
  h.wait_for_timeout(500)
 end=time.monotonic()+15
 while time.monotonic()<end:
  for x in (h,g):run(x,'pump(performance.now(),0);true')
  if run(g,'online.link.rx')==goal and run(h,'online.link.queue.length+online.link.inbox.length')==0 and run(g,'online.link.inbox.length')==0:break
  h.wait_for_timeout(30)
 else:raise TimeoutError(label)
 assert run(h,'online.link.stats.route')==route,label
 assert run(g,'window.applied.length===new Set(window.applied).size')
 print(label,route,goal-before,drop)
def suspend(label):
 # Real transport and normal channel handlers, synthetic mobile lifecycle.
 run(g,"dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
 h.wait_for_function("game('!!online.pause')",timeout=8000)
 for x in (h,g):
  assert run(x,"(()=>{const n=online.tick;pump(performance.now(),50);return n===online.tick})()")
 run(g,"dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
 for _ in range(240):
  if all([run(x,"pump(performance.now(),0);!online.pause") for x in (h,g)]):break
  h.wait_for_timeout(40)
 else:raise TimeoutError(label)
 print('resumed',label)
try:
 run(h,'openNetwork()')
 assert run(h,'!!netSession?.created')
 room=run(h,'netSession.room')
 run(g,'openNetwork('+json.dumps(room)+')')
 for x in (h,g):
  x.wait_for_function("game('!!netSession?.established')",timeout=25000)
  run(x,'readyOnline()')
 for x in (h,g):
  x.wait_for_function("game('!!online&&directHealthy(netSession)')",timeout=25000)
  run(x,"""(()=>{
   const available=directHealthy,accept=incoming;
   window.applied=[];window.direct=true;
   directHealthy=s=>window.direct&&available(s);
   incoming=e=>{window.applied.push(e.id);accept(e)};
  })()""")
 exchange('rtc','pitch',"hostInput('pitch',[0,110,0],1,0)")
 for i in range(100):
  for x in (g,h):run(x,'pump(performance.now(),0);true')
  if not run(h,'online.awaitStart'):break
  h.wait_for_timeout(25)
 assert not run(h,'online.awaitStart')
 exchange('firebase','release',"for(let i=0;i<30;i++)fixedStep()")
 suspend('release')
 for x in (h,g):
  run(x,"""online.preRoll=0;while(online.tick<31)fixedStep();
   for(let k=1;k<=3;k++)spawnRunner(basePoints[k].x,basePoints[k].z,k);
   ballState.phase='hit';ballState.pos.set(15,4,20);ballState.vel.set(0,3,8);
   ballState.passedMinimum=true;beginRunning();true""")
 exchange('rtc','flight',"updateEvents('pitch')")
 suspend('flight')
 for x in (h,g):run(x,"for(let i=0;i<20;i++)updateRunning(1/60,gameTime());true")
 exchange('firebase','advance',"emit('input',{kind:'run',side:0,value:1});changeRun(1)",True)
 suspend('advance')
 exchange('rtc','return',"emit('input',{kind:'run',side:0,value:-1});changeRun(-1)")
 exchange('firebase','catch',"holdBall(fielders[0]);updateEvents('hit')",True)
 suspend('catch')
 exchange('rtc','cover',"startRelay(2);updateEvents('field')",True)
 exchange('firebase','throw',"""relay.receiver.model.position.set(relay.p.x,0,relay.p.z);
 for(let i=0;i<30&&relay.stage==='cover';i++)updateRelay(1/60,gameTime()+i*STEP);if(relay.stage!=='flight')throw Error('throw');updateEvents('field')""")
 exchange('rtc','double play',"""holdBall(fielders[1]);checkBase(2,fielders[1]);checkBase(1,fielders[1]);
 if(count.outs!==2)throw Error('double play');updateEvents('field')""",True)
 exchange('firebase','third out',"count.outs=3;updateMatch(gameTime());updateEvents('field')",True)
 suspend('third out')
 exchange('rtc','change',"online.time=nextPitchAt+1;updateMatch(gameTime());updateEvents('idle')")
 assert run(h,'[match,count,runs]')==run(g,'[match,count,runs]')
 assert run(g,'window.verified>=3&&applied.length===online.link.rx')
 print('confirmed',run(g,'[window.verified,applied.length,online.link.stats.duplicates]'))
 # Unregistered, isolated room only. Use real scoring and send the actual
 # checkpoints, including a dropped first attempt, on alternate paths.
 assert run(h,'!netSession.entry && match.side===1 && match.inning===1 && !count.outs')
 exchange('firebase','extra out',"""
  ballState.phase='hit';ballState.active=ballState.passedMinimum=true;beginRunning();
  holdBall(fielders[1]);
  for(let i=1;i<=900&&runningPlay.batter.base===0;i++)stepRunner(runningPlay.batter,1/60,i*1000/60);
  changeRun(1);stepRunner(runningPlay.batter,1/60,gameTime());
  retireRunner(runningPlay.batter,'タッチアウト');closeFieldPlay();updateRunning(1/60,gameTime());
  emit('boundary',checkpoint())""",True)
 def verify(label,n):
  for p in (h,g):
   assert run(p,"updateHud();[document.querySelector('#call').textContent,document.querySelector('#resultFlash.show')?.textContent,hits[1],count.outs]")==[label,label,n,1]
 verify('OUT!',1)
 exchange('rtc','pocket',"""
  resetBall();ballState.phase='hit';ballState.active=ballState.passedMinimum=true;
  ballState.pos.set(46.6,.42,36);beginRunning();runningPlay.error=true;finishStoppedHit();
  for(let i=1;i<=900&&runningPlay;i++)updateRunning(1/60,gameTime()+i*1000/60);
  emit('boundary',checkpoint())""")
 verify('HIT!',2)
 exchange('firebase','walkoff',"""
  for(let i=0;i<2*settings.innings && match.inning<settings.innings+1;i++){
    if(match.side===1&&match.inning===settings.innings)break;
    for(let k=0;k<9&&count.outs<3;k++)finalizeCall('STRIKE','test');
    updateMatch(nextPitchAt+1);
  }
  ballState.phase='hit';ballState.active=true;beginRunning();finishHitResult('HOME RUN','test');
  for(let i=1;i<=1800&&runningPlay;i++)updateRunning(1/60,gameTime()+i*1000/60);
  updateEvents('hit')""")
 a,b=[run(p,"[match,count,hits,scoreTableHTML(),document.querySelector('#summaryTable').innerHTML]") for p in (h,g)]
 assert a==b and a[0]['over'] and a[0]['score']==[0,1] and a[2]==[0,3]
finally:
 for x in [g,h]:run(x,'if(netSession)stopSignaling(netSession);true')
 run(h,'netSession?.created?netSession.fb.dbSdk.remove(path(netSession)):null')
 browser.close()
 pw.stop()
