"""Sample renderer input, separately using synthetic vs actual frame clocks."""
from harness import page,browser,pw,run,json
from statistics import mean
from math import dist,ceil
import random
peers=[page(),page()]
for x in peers:
 run(x,"""window.originalRender=renderer.render.bind(renderer);
 renderer.render=(...args)=>{
  if(window.real)originalRender(...args);
  if(!online.live)return;
  traces.push([at,online.tick,ballState.phase,ball.position.toArray(),
   [...fielders.map(f=>f.model),...runners.map(r=>r.model)].map(m=>[m.id,m.position.toArray()]),
   swingActive,online.contact?.pos||null,online.link.stats.corrections]);
 };true""")
def measure(rows):
 speeds=[];steps=[];rsteps=[];acc=[];back=stop=jump=0
 last={};player_jumps=turns=holds=0;player_acc=[]
 first=None
 for a,b in zip(rows,rows[1:]):
  dt=(b[0]-a[0])/1000
  if a[2]!=b[2] or dt<=0:continue
  if b[2]=='pitch':
   d=dist(b[3],a[3]);steps.append(d)
   if speeds:acc.append(abs(speeds[-1]-d/dt))
   speeds.append(d/dt)
   back+=b[3][2]>a[3][2]+.042
   stop+=d<.0001
   jump+=d>36*dt+.42
  for key,pos in b[4]:
   old=dict(a[4]).get(key)
   if old:
    delta=dist(old,pos)
    vector=[(v-u)/dt for v,u in zip(pos,old)]
    if delta>.0001:rsteps.append(delta)
    player_jumps+=delta>10*dt+.42
    if key in last:
     speed,prev=last[key]
     if speed>.01:
      turns+=sum(v*u for v,u in zip(vector,prev))<-.01
      holds+=delta<.0001
      player_acc.append(abs(speed-delta/dt))
    last[key]=(delta/dt,vector)
 def stats(v):
  return [round(f,4) for f in (mean(v),sorted(v)[ceil(.95*len(v))-1],max(v))] if v else []
 kick=next((v[0] for v in rows if v[5]),None)
 hit=next((v[0] for v in rows if v[6]),None)
 return dict(frames=len(rows),ball=stats(steps),players=stats(rsteps),player_acc=stats(player_acc),player_jumps=player_jumps,turns=turns,holds=holds,speed_change=stats(acc),reverse=back,stops=stop,jumps=jump,corrections=rows[-1][-1],kick_to_hit=None if kick is None or hit is None else round(hit-kick,2))
def trial(mode,rtt,jitter,seed=9812):
 rng=random.Random(121)
 traces=[[],[]];wire=[]
 for i,x in enumerate(peers):
  run(x,f"""window.seed={seed};online=null;netSession={{room:'test',subscriptions:[]}};netMode='{['host','guest'][i]}';
  localSide={i};openLineup();crypto.getRandomValues(new Uint32Array(1));openLineup();beginOnline();window.traces=[];window.at=0;window.real=false;window.inputAt=null;true""")
 run(peers[0],"hostInput('pitch',[0,120,-1],1,0)")
 for t in range(0,25000,100):
  ended=[]
  for i,x in enumerate(peers):
   arrived=[p for at,k,p in wire if k==i and at<=t]
   wire=[w for w in wire if w[1]!=i or w[0]>t]
   durations=[100/6]*6 if i==0 or mode==60 else [100/3]*3 if mode==30 else [9,24,12,35,20]
   packet,rows,done=run(x,"""(()=>{
    const l=online.link;
    for(const d of %s)l.receive(d,at);
    for(const e of l.inbox.splice(0))incoming(e);
    for(const dt of %s){
     if(!localSide&&ballState.phase==='pitch'&&!ballState.swingAttempted&&ballState.pos.z<10){
      window.inputAt=at;netAction('swing',[ballState.pos.x,.6]);
     }
     window.at+=dt;online.clock.step(dt,fixedStep);
     renderOnline(online);
    }
    return [l.packet(at),traces.splice(0),online.play===1&&!online.live&&!l.queue.length]
   })()"""%(json.dumps(arrived),json.dumps(durations)))
   traces[i].extend(rows);ended.append(done)
   if packet:wire.append((t+100+rtt/2+rng.uniform(-jitter,jitter),1-i,packet))
  if all(ended):break
 assert all(ended)
 a,b=traces
 host={row[1]:row[0] for row in a}
 lag=[v[0]-host[v[1]] for v in b if v[1] in host and v[2]=='pitch']
 stats=measure(b)
 latency=next(v[0] for v in a if v[5])-run(peers[0],'inputAt')
 contact_delta=next((round(v[0],1) for v in b if v[6]),None)
 host_hit=next((round(v[0],1) for v in a if v[6]),None)
 print(seed,mode,rtt,jitter,'contact lag',round(contact_delta-host_hit,1) if contact_delta and host_hit else None,'lag mean/max',round(mean(lag),2),round(max(lag),2),'input',round(latency,2),stats)
 assert stats['ball'] and stats['reverse']==stats['jumps']==stats['stops']==0
 assert bool(contact_delta)==bool(host_hit)
 assert stats['player_jumps']==0
for seed in [20]:
 trial(60,0,0,seed)
seed=12
for m in (60,30,'variable'):
 for r,j in ((0,0),(300,90),(1000,240)):trial(m,r,j,seed)
# Real rAF and GPU submissions, synthetic invitation with live host pitch data.
h,g=peers
run(h,"online=null;openLineup();beginOnline();hostInput('pitch',[0,120,-1],1,0);true")
pitch=run(h,'online.link.queue[0]')
rows=run(g,"""(async()=>{
 online=null;openLineup();beginOnline();incoming(%s);traces=[];real=true;
 let prev=performance.now();
 for(let i=0;i<180&&ballState.phase!=='idle';i++){
  const now=await new Promise(requestAnimationFrame);at=now;
  online.clock.step(now-prev,fixedStep);prev=now;renderOnline(online);
  if(online.tick>200)break;
 }
 return traces
})()"""%json.dumps(pitch))
print('actual guest rAF',measure(rows))
assert measure(rows)['ball']
# Record an entire hit sequence and replay its real event stream at measured rAF intervals.
stream=run(h,"""(()=>{
 window.seed=12;online=null;openLineup();crypto.getRandomValues(new Uint32Array(1));openLineup();
 beginOnline();hostInput('pitch',[0,120,-1],1,0);
 for(let i=0;i<900&&online.live;i++){
  if(ballState.phase==='pitch'&&!ballState.swingAttempted&&ballState.pos.z<10)netAction('swing',[ballState.pos.x,.6]);
  fixedStep();
 }
 return online.link.queue
})()""")
rows=run(g,"""(async()=>{
 online=null;openLineup();beginOnline();traces=[];real=true;
 for(const e of %s)incoming(e);
 let prev=performance.now();
 for(let i=0;i<360&&online.live;i++){
  const now=await new Promise(requestAnimationFrame);at=now;
  online.clock.step(now-prev,fixedStep);prev=now;renderOnline(online);
 }
 return traces
})()"""%json.dumps(stream))
print('actual guest rAF replay',measure(rows))
assert measure(rows)['players'] and measure(rows)['kick_to_hit'] is not None
# Contact must not build geometry even with three occupied bases.
for p in peers:
 result=run(p,"""(()=>{
  clearRunners();initEngine();
  const available=new Set(spareRunners),times=[];
  for(let i=0;i<50;i++){
   for(let base=1;base<=3;base++)spawnRunner(0,0,base);
   const t=performance.now();beginRunning();times.push(performance.now()-t);
   if(new Set(runners.map(r=>r.model)).size!==4)throw Error('shared runner');
   for(const r of runners){
    const m=r.model;
    if(!available.has(m)||m.parent!==world||
       JSON.stringify(pose(m).slice(3))!==JSON.stringify(m.userData.initialPose.slice(3)))
      throw Error('new model or stale pose');
    m.rotation.y=2;m.userData.rig.rLeg.hip.rotation.x=1;
   }
   clearRunners();
   if(spareRunners.length!==4)throw Error('pool leak');
  }
  times.sort((a,b)=>a-b);return [netMode,times[25],times[47],times[49]]
 })()""")
 print('loaded contact median/p95/max ms',result)
browser.close()
pw.stop()
