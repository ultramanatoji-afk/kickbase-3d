from harness import browser, pw, page, run, root, url, json
p=page()
print(run(p,"""(()=>{
document.getElementById('titleCpu').click();document.getElementById('lineupStart').click();
let samples=[];for(let j=0;j<20;j++){
resetBall();nextPitchAt=0;startPitch();let start=performance.now();
for(let i=0;i<60;i++){let now=windupStart+i*1000/60;updatePitcherAnim(now);updateBall(1/60,now)}
samples.push(performance.now()-start)}
renderer.render(scene,camera);
return [ballState.phase,samples.sort((a,b)=>a-b)]})()"""))
def checks(p,body):
 return run(p,'(()=>{'+body+'})()')
print(checks(p,"""
let cases=[];
const ok=(x,n)=>{if(!x)throw Error(n);cases.push(n)};
ok(netMode==='cpu'&&!choosingLineup,'CPU');
ok(validSetup({teams,bat:battingOrders,field:fieldOrders}),'lineup');
const b=ballState;
resetMatch();
b.pos.set(16,.42,strikeZ);b.bounces=2;ok(classifyPitch()[0]==='BALL','ball');
b.bounces=3;ok(classifyPitch()[0]==='STRIKE','strike');
for(const spin of [-1,0,1]){
 resetBall();selectSpin(spin);startPitch();
 ok(Math.sign(b.pitchSpin)===spin,'spin '+spin);
}
resetBall();b.phase='hit';b.active=true;
b.pos.set(10,.43,30);b.vel.set(1,-10,1);integrateBallFlight(b,.004);
ok(b.vel.y>0&&b.groundTouched,'floor');
b.vel.set(2,0,2);integrateBallFlight(b,.004);ok(b.vel.x<2&&b.vel.y===0,'ground');
b.pos.y=ceilingH;b.vel.y=5;integrateBallFlight(b,.004);ok(b.vel.y<0,'ceiling');
b.fairLocked=true;b.pos.set(-.3,1,10);b.vel.set(-10,0,0);collideHitWalls();ok(b.vel.x>0,'wall');
const pillar=pillarDefs[0];b.pos.set(pillar.x+pillar.w/2+.2,1,pillar.z);b.vel.x=-5;collideHitPillars();ok(b.vel.x>0,'pillar');
registerFoul('test');ok(b.result==='FOUL'&&count.strikes===1,'foul');
for(const kind of ['HOME RUN','2BH','SINGLE']){
 resetMatch();b.phase='hit';b.active=true;beginRunning();
 b.pos.set((RESULT_X0+RESULT_X1)/2,2,kind==='2BH'?TWO_BH_Z:HR_BEYOND_Z+1);
 b.passedMinimum=true;b.groundTouched=kind==='2BH';
 if(kind==='SINGLE')finishHitResult(kind,'test');else updateHitZones();
 ok(b.result===kind,kind);
 for(let t=0;t<1800;t++)updateRunning(1/60,t*1000/60);
 ok(kind==='HOME RUN'?match.score[0]===1:runners[0].base===(kind==='2BH'?2:1),'advance '+kind);
}
resetMatch();for(let i=0;i<9;i++)finalizeCall('STRIKE','test');ok(count.outs===3,'three outs');
updateMatch(1e10);ok(match.side===1,'change');
match.inning=7;addRun();updateMatch(1e10);ok(match.over&&match.score[1]===1,'walkoff');
resetMatch();ok(!match.over&&match.inning===1,'new game');
return cases
"""))
print(run(p,(root/'tests/scenarios.js').read_text()))
q=page()
for side in [0,1]:
 for i,x in enumerate([p,q]):
  run(x,f"online=null;netMode='{['host','guest'][i]}';localSide={side^i};netSession={{room:'test',subscriptions:[]}};openLineup();beginOnline();true")
 run(q,'teams='+json.dumps(run(p,'teams'))+';true')
 def send(src,dst):
  data=run(src,'online.link.packet(online.time)')
  if data:run(dst,'online.link.receive('+json.dumps(data)+',online.time);for(const e of online.link.inbox.splice(0))incoming(e);true')
 for spin in [-1,0,1]:
  run([q,p][side],f"netAction('pitch',[0,100,{spin}])")
  send(q,p);send(p,q);send(q,p)
  for j in range(150):
   for x in [p,q]:
    run(x,"for(let i=0;i<12;i++){if(localSide===match.side&&ballState.phase==='pitch'&&ballState.pos.z<9&&!ballState.swingAttempted)netAction('swing',[ballState.pos.x,.6]);fixedStep()}true")
   send(p,q);send(q,p)
   if all(run(x,"!online.live&&!waitingForPitch()&&online.play>="+str(spin+2)) for x in [p,q]):break
  a,b=[run(x,'[online.play,match,count,ballState.result,runners.map(r=>r.base),online.live]') for x in [p,q]]
  print(side,spin,a,b)
  assert a==b and not a[-1] and a[0]==spin+2
# One run via four walks followed by strikeouts on both sides.
for i,x in enumerate([p,q]):
 run(x,f"online=null;netMode='{['host','guest'][i]}';localSide={i};openLineup();beginOnline();KICKER.x=kicker.position.x=BATTER_CENTER-BATTER_X_RANGE;true")
for n in range(1,144):
 attack=run(p,'match.side')
 run([q,p][attack],"netAction('pitch',[8,140,0])")
 send(q,p);send(p,q);send(q,p)
 for x in [p,q]:
  run(x,'for(let i=0;i<36;i++)fixedStep();true')
 if n>16:run([p,q][attack],"netAction('swing',[BATTER_CENTER-BATTER_X_RANGE,.1])")
 send(q,p);send(p,q)
 for x in [p,q]:
  run(x,"for(let i=0;i<1500&&(online.live||waitingForPitch()||halfEnding);i++)fixedStep();true")
 for _ in range(5):send(p,q);send(q,p)
 a,b=[run(x,'[online.play,match,count,ballState.result,runners.map(r=>r.base),online.live]') for x in [p,q]]
 assert a==b and a[0]==n and not a[-1],(n,a,b)
 if a[1]['over']:break
 for x in [p,q]:run(x,'for(let i=0;i<600&&waitingForPitch();i++)fixedStep();true')
print('full match',n,a)
assert n==142 and a[1]['over'] and a[1]['score']==[1,0]
for x in [p,q]:
 assert run(x,"incoming({kind:'action',play:1,data:{kind:'run',value:1}});match.over&&match.score[0]===1")
print(run(p,(root/"tests/rewind.js").read_text()))
run(p,"localSide=0;true")
for x in [p,q]:run(x,"openLineup();beginOnline();true")
fixture=(root/'tests/field-recovery.js').read_text()
official=run(p,fixture)
run(q,fixture)
run(q,"replay({kind:'field',data:"+json.dumps(official)+"});true")
for x in [p,q]:
 assert run(x,"[fielders.indexOf(possession),count.outs,runners.map(r=>r.target)]")==[0,0,[2,1]]
for command,stage in [("startRelay(1)","cover"),("relay=null;holdBall(fielders[0]);startRunnerThrow()","aim"),("for(let i=0;i<30&&relay?.stage==='aim';i++)updateRelay(1/60,gameTime())","runner"),("recoverThrow()","recover")]:
 official=run(p,command+";updateEvents('field');online.link.queue.at(-1).data")
 run(q,"holdBall(fielders[1]);replay({kind:'field',tick:online.tick,data:"+json.dumps(official)+"});true")
 assert run(q,'relay.stage')==stage
 assert run(q,'updateRelay(1/60,gameTime());ballState.pos.toArray().every(Number.isFinite)')
print('field recovery before boundary')
# Real browser SCTP, signaling via Playwright. RTDB writes use an in-memory adapter.
for x in [p,q]:
 run(x,"""openLineup();beginOnline();
 Object.assign(netSession,{established:true,role:netMode,pending:{},latest:{},transportReady:true,
 fb:{dbSdk:{ref:(_,k)=>k,set:async(k,raw)=>window.writes.push(raw)}}});
 window.writes=[];bindChannel(netSession,{});
 window.pc=new RTCPeerConnection({iceServers:[]});
 pc.ondatachannel=e=>attachDirectChannel(netSession,e.channel);
 window.sdp=async type=>{
  await pc.setLocalDescription(await pc[type]());
  if(pc.iceGatheringState!=='complete')await new Promise(resolve=>pc.onicegatheringstatechange=()=>{if(pc.iceGatheringState==='complete')resolve()});
  return pc.localDescription.toJSON()
 };true""")
offer=run(p,"for(const label of ['kb-motion','kb-control'])attachDirectChannel(netSession,pc.createDataChannel(label));sdp('createOffer')")
answer=run(q,"pc.setRemoteDescription("+json.dumps(offer)+").then(()=>sdp('createAnswer'))")
run(p,"pc.setRemoteDescription("+json.dumps(answer)+")")
print("ICE candidates",offer["sdp"].count("candidate:"),answer["sdp"].count("candidate:"))
for x in [p,q]:x.wait_for_function("game('directHealthy(netSession)')",timeout=10000)
run(p,"emit('input',{kind:'move',side:0,value:14});sendNet(online.link.packet(1))")
q.wait_for_function("game('online.link.rx===1')")
run(p,"netSession.rtcLastRx=-Infinity;emit('input',{kind:'move',side:0,value:15});sendNet(online.link.packet(10))")
raw=run(p,"writes.pop()")
run(q,"netSession.channel.onmessage({data:"+json.dumps(raw)+"})")
run(p,"netSession.rtcLastRx=performance.now();emit('input',{kind:'move',side:0,value:16});sendNet(online.link.packet(20))")
q.wait_for_function("game('online.link.rx===3')")
assert run(p,'online.link.stats.switches')==2
assert run(q,"for(const e of online.link.inbox.splice(0))incoming(e);KICKER.x") == 16
print('RTC -> memory relay -> RTC')
# During a pitch force a direct path outage. The normal pump chooses the route.
run(q,"netAction('pitch',[8,130,0])")
for frame in range(300):
 for src,dst in [(q,p),(p,q)]:
  run(src,"netSession.rtcLastRx="+("-Infinity" if 3<=frame<10 else "performance.now()")+";pump(performance.now(),100);true")
  for payload in run(src,'writes.splice(0)'):
   run(dst,"netSession.channel.onmessage({data:"+json.dumps(payload)+"})")
 p.wait_for_timeout(10)
 if all(run(x,'online.play===1&&!online.live&&!online.link.queue.length') for x in (p,q)):break
else:raise AssertionError('in-play route switch did not recover')
assert run(p,'online.link.stats.switches')>=4
assert run(p,'[match,count,ballState.result]')==run(q,'[match,count,ballState.result]')
print('mid-pitch transport recovery')
assert checks(p,"showInvite({room:newRoomId()});const u=new URL(document.querySelector('#inviteBox input').value);return ROOM_RE.test(u.searchParams.get('room'))&&u.searchParams.get('v')===NET_VERSION")
for x in [p,q]:x.close()
p=browser.new_page()
p.route('https://cdn.jsdelivr.net/**',lambda r:r.fulfill(path=root.parent/'bench'/r.request.url.split('/')[-1],headers={'Access-Control-Allow-Origin':'*','Content-Type':'text/javascript'}))
p.goto(url+'manifest.webmanifest')
p.evaluate("caches.open('kickbase-shell-stable-v2')")
p.evaluate("caches.open('kickbase-shell-4.0.0-dev')")
p.evaluate("caches.open('kickbase-shell-4.0.0-rc')")
p.evaluate("caches.open('kickbase-shell-4.0.0')")
p.evaluate("caches.open('kickbase-shell-4.1.0')")
p.evaluate("caches.open('kickbase-shell-4.1.1')")
p.evaluate("caches.open('kickbase-shell-4.6.0-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.0-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.1-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.1-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.2-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.2-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.3-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.4-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.7.3-icon7')")
p.evaluate("caches.open('kickbase-shell-4.8.0-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.8.1-dev-icon7')")
p.evaluate("caches.open('kickbase-shell-4.5.0-icon7')")
p.evaluate("caches.open('kickbase-shell-4.3.1-icon7')")
p.evaluate("caches.open('kickbase-shell-4.3.0-icon7')")
p.evaluate("caches.open('kickbase-shell-4.2.1-icon7')")
p.evaluate("caches.open('kickbase-shell-4.2.0')")
p.evaluate("caches.open('kickbase-shell-4.1.1-dev')")
p.goto(url+'index.html')
p.evaluate('navigator.serviceWorker.ready')
p.wait_for_function("!!navigator.serviceWorker.controller")
keys=p.evaluate('caches.keys()')
assert "kickbase-shell-4.0.0-dev" not in keys
assert "kickbase-shell-4.0.0" not in keys
assert "kickbase-shell-4.1.0" not in keys
assert "kickbase-shell-4.1.1" not in keys
assert "kickbase-shell-4.0.0-rc" not in keys
assert 'kickbase-shell-stable-v2' not in keys and 'kickbase-shell-4.8.1-icon7' in keys,keys
assert "kickbase-shell-4.2.0" not in keys
assert "kickbase-shell-4.2.1-icon7" not in keys
assert "kickbase-shell-4.3.0-icon7" not in keys
assert "kickbase-shell-4.6.0-icon7" not in keys
assert "kickbase-shell-4.7.0-dev-icon7" not in keys
assert "kickbase-shell-4.7.1-dev-icon7" not in keys
assert "kickbase-shell-4.7.1-icon7" not in keys
assert "kickbase-shell-4.7.2-dev-icon7" not in keys
assert "kickbase-shell-4.7.2-icon7" not in keys
assert "kickbase-shell-4.7.3-dev-icon7" not in keys
assert "kickbase-shell-4.7.4-dev-icon7" not in keys
assert "kickbase-shell-4.7.3-icon7" not in keys
assert "kickbase-shell-4.8.0-dev-icon7" not in keys
assert "kickbase-shell-4.8.1-dev-icon7" not in keys
assert "kickbase-shell-4.5.0-icon7" not in keys
assert "kickbase-shell-4.3.1-icon7" not in keys
for asset in ("profile.mjs","spark.mjs"):
 assert p.evaluate("a=>caches.match(a).then(Boolean)","./"+asset+"?v=4.8.1")
for asset in ["manifest.webmanifest","icon-180.png","icon-192.png","icon-512.png"]:
 assert p.evaluate("path=>caches.match('./'+path+'?v=7').then(Boolean)",asset)
assert p.evaluate("caches.match('./engine.mjs?v=4.8.1').then(Boolean)")
p.context.set_offline(True)
p.reload()
assert p.title().endswith('v4.8.1')
assert "kickbase-shell-4.1.1-dev" not in keys
p.click("#titleLearn")
p.wait_for_selector("#coach")
p.click("#lessonSkip")
for _ in range(3): p.click('#lessonAction')
p.wait_for_selector('#aimSlider')
p.click("#lessonSkip")
for _ in range(6): p.click('#lessonAction')
p.wait_for_selector("#oneHandPad")
p.click("#lessonEnd")
print('PWA shell upgrade + offline navigation')
browser.close()
pw.stop()
