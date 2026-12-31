"""Playwright deterministic network. Uses real game steps, synthetic transport time."""
from harness import browser,pw,page,run,json
import random,math,statistics,os,subprocess
baseline=os.environ.get('BASELINE')
source=subprocess.check_output(['git','show',baseline+':index.html']).decode() if baseline else None
players=[page(source=source),page(source=source)]
paired=False
def scenario(rtt,side,jitter=0,loss=0,outage=0,stall=0,case=None,plate=None):
 rng=random.Random(20261220)
 wire=[]
 coords=[{},{}]
 hits=[{},{}]
 rotation=[{},{}]
 athletes=[{},{}]
 totals=[0,0]
 for i,x in enumerate(players):
  if plate:x.evaluate('window.seed=771122')
  run(x,f"online=null;netMode='{['host','guest'][i]}';localSide={side^i};netSession={{room:'sim',subscriptions:[]}};openLineup();beginOnline();online.link.lastRx=0;true")
 if plate:
  for x in players:
   run(x,"""(()=>{
    // Capture the local call before any end-of-play checkpoint is applied.
    window.observedCall=null;
    if(window.tracking)return;
    window.tracking=true;const original=updateBall;
    updateBall=(dt,now)=>{
     original(dt,now);
     const b=ballState;
     if(!observedCall&&b.phase==='through'&&b.pos.z<strikeZ-1.55)
      window.observedCall=[online.tick,b.pendingCall,b.bounces,b.pos.toArray(),fieldAbility(fielders[0])];
    };
   })()""")
 if side==1 and rtt==0:
  global paired_seed,paired_setup
  paired_seed=players[0].evaluate('seed')
  paired_setup=run(players[0],'[teams,battingOrders,fieldOrders]')
 if paired and not plate:
  players[0].evaluate('s=>{seed=s}',paired_seed)
  run(players[0],'[teams,battingOrders,fieldOrders]='+json.dumps(paired_setup)+';true')
 speed,spin,z,offset,skill=case or (120,-1,10,0,0)
 if case:run(players[0],f"batterAbility().contact={skill};batterAbility().power={skill};true")
 aim=0
 if plate:
  speed,spin,aim=plate
  z=-1
  run(players[0],'''(()=>{
   window.seed=52933;
   // Same teams and pitch samples for the byte comparison across builds.
   for(const a of teams.flat())for(const k of abilityKeys)a[k]=74;
   Object.assign(fieldAbility(fielders[0]),{pitch:91,control:100,slider:83,shoot:83});
   KICKER.x=kicker.position.x=strikeCenter+5*%d;
  })()'''%(-1 if aim>=0 else 1))
 run(players[1-side],f"netAction('pitch',[{aim},{speed},{spin}])")
 for t in range(0,45000,50):
  done=[]
  for i,x in enumerate(players):
   if i and 1300<=t<1300+stall:continue
   due=[v for v in wire if v[0]<=t and v[1]==i]
   wire=[v for v in wire if v not in due]
   # Each pair advances 50ms. Host at 60Hz, guest at 40Hz.
   state=run(x,"""(()=>{
    const t=%d,l=online.link,track=[];
    for(const packet of %s)l.receive(packet,t);
    for(const e of l.inbox.splice(0))incoming(e);
    for(let f=0;f<%d;f++)online.clock.step(50/%d,()=>{
     if(match.side===localSide&&ballState.phase==='pitch'&&!ballState.swingAttempted&&ballState.pos.z<%d)
       netAction('swing',[ballState.pos.x+%f,.6]);
     fixedStep();
     if(['pitch','hit'].includes(ballState.phase))track.push([online.tick,ballState.pos.toArray(),ballState.phase,ballState.bounces,ballState.pitchSpin,fielders.map(f=>f.model.position.toArray()),runners.map(r=>[r.netId,r.model.position.toArray()])]);
    });
    return [l.packet(t),track,online.play===1&&!online.live&&!l.queue.length]
   })()"""%(t,json.dumps([v[2] for v in due]),3-i,3-i,z,offset))
   packet,points,ready=state
   done.append(ready)
   for k,pos,phase,n,spin_left,field,base in points:
    for j,v in enumerate(field):athletes[i][k,'fielder',j]=v
    for j,v in base:athletes[i][k,'runner',j]=v
    (coords if phase=='pitch' else hits)[i][k]=pos
    if phase=='pitch':rotation[i][k]=(n,spin_left)
   if packet:
    totals[i]+=len(json.dumps(packet,ensure_ascii=False,separators=(',',':')).encode())
    if rng.random()<loss or 1100<=t<1100+outage:continue
    at=t+max(0,rtt/2+rng.uniform(-jitter,jitter))
    wire.append((at,1-i,packet))
    if jitter and rng.random()<.25:wire.append((at+150,1-i,packet))
  if done==[True,True]:break
 else:raise AssertionError(('timeout',rtt,side))
 a,b=[run(x,'[match,count,runs,ballState.result,runners.map(r=>[r.netId,r.base,r.target]),teams,battingOrders,fieldOrders,online.seed,hits,settings.innings]') for x in players]
 assert a==b,(rtt,side,a[:5],b[:5])
 diff=[math.dist(v,athletes[1][k]) for k,v in athletes[0].items() if k in athletes[1]]
 print('athletes',len(diff),'mean/max',statistics.mean(diff),max(diff))
 labels=[run(x,'updateHud();document.getElementById("call").textContent') for x in players]
 assert labels[0]==labels[1],labels
 errors=[math.dist(coords[0][k],coords[1][k]) for k in coords[0].keys()&coords[1].keys()]
 assert len(errors)>10
 assert all(rotation[0][k]==rotation[1][k] for k in coords[0].keys()&coords[1].keys())
 print('network',rtt,side,jitter,loss,outage,stall,'ms',t,'bytes',totals,'samples',len(errors),'mean/max',statistics.mean(errors),max(errors),'result',a[3])
 assert max(errors)<=.042
 impacts=[run(x,'online.contact?.pos') for x in players]
 deviations=[math.dist(hits[0][k],hits[1][k]) for k in hits[0].keys()&hits[1].keys()]
 print("impact",math.dist(*impacts) if all(impacts) else [bool(v) for v in impacts],"hit",len(deviations),max(deviations,default=None))
 assert bool(impacts[0])==bool(impacts[1])
 if all(impacts):assert math.dist(*impacts)<=.042
 assert max(deviations,default=0)<=.042
 if plate:
  left,right=[run(x,'observedCall') for x in players]
  assert left and left==right and left[1][0]==a[3],(plate,left,right,a[3])
  if speed==110 and not baseline:assert left[1][0]=='STRIKE',left
  print('plate',plate,side,left[1],left[2])
  return left[1]
 return [a[3],impacts[0],run(players[0],'online.contact?.vel')]
if not os.getenv('PLATE_ONLY'):
 for rtt in (0,50,100,300,500,1000):
  for side in (0,1):scenario(rtt,side)
 scenario(100,0,40,.05,500,0)
 scenario(300,1,120,.10,1000,500)
 scenario(1000,0,400,.25,3000,1000)
 paired=True
 for rtt in [50,300,1000]:
  outcomes=[scenario(rtt,i) for i in (0,1)]
  assert outcomes[0]==outcomes[1],outcomes
 for rtt in [50,300,1000]:
  for case in [(90,0,8,-.3,45),(120,1,10,0,75),(150,-1,6,.3,98)]:
   a,b=[scenario(rtt,i,case=case) for i in (0,1)]
   assert a==b,(rtt,case,a,b)
 for case in [(70,-1,8,0,90),(180,1,9,0,86),(180,0,8,0,74)]:
  a,b=[scenario(300,i,case=case) for i in (0,1)]
  assert a==b,(case,a,b)

outcomes=[]
for i in [0,1]:
 for plate in [(70,0,-5),(125,0,5),(180,0,0),(125,-1,6),(125,1,-6),(70,1,1),(180,-1,-5),(125,0,0),(125,0,-5.2),(110,-1,-3.1),(110,1,3.1)]:
  outcomes.append(scenario(300,i,120,.1,1000,500,plate=plate))
assert {x[0] for x in outcomes}=={'STRIKE','BALL'}
assert any('Crocs' in x[1] for x in outcomes)
print('verified checkpoints',run(players[1],'window.verified'))
browser.close()
pw.stop()
