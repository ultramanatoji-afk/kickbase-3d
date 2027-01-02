"""After abandoning a lesson, play three innings on two clients over a virtual wire."""
import json
from harness import browser, pw, page, run
peers=[page(), page()]
for i,p in enumerate(peers):
    p.click('#titleLearn')
    for _ in range(3): p.click('#lessonSkip')
    for _ in range(9): p.click('#lessonAction')
    p.click('#lessonEnd')
    p.wait_for_selector('#titleScreen')
    # Reproduce the pre-lineup RNG state of 2c02c3c. Three.js UUIDs use
    # Math.random too, so removing a demo ball must not change our rosters.
    p.evaluate("window.seed=1723447875")
    run(p, "netMode='%s';localSide=%d;netSession={room:'sim',subscriptions:[]};openLineup();settings.innings=3;beginOnline();online.link.lastRx=0;true"%(['host','guest'][i],i))

assert run(peers[0],'teams')==run(peers[1],'teams')
wire=[None,None]
for t in range(0,1200000,100):
    results=[]
    for i,p in enumerate(peers):
        packet,result=run(p,"""(()=>{
          const t=%d,l=online.link,packet=%s;
          if(packet)l.receive(packet,t);
          for(const e of l.inbox.splice(0))incoming(e);
          if(!match.over){
            const attack=match.side===localSide;
            if(!attack&&!online.live&&!waitingForPitch()&&!halfEnding&&!runningPlay&&!ballState.active)
              netAction('pitch',[0,120,0]);
            if(!attack&&possession&&!relay&&runningPlay&&runners.some(runnerMoving)){
              const c=defensiveChoice(possession);
              if(c)netAction(c.stage==='runner'?'runner':'throw',c.b||1);
            }
            for(let f=0;f<6;f++){
              if(attack&&match.side===0&&ballState.phase==='pitch'&&!ballState.swingAttempted&&ballState.pos.z<5.3)
                 netAction('swing',[ballState.pos.x,online.play%%2?.7:0]);
              fixedStep();
            }
          }
          return [l.packet(t),[match.over,match.inning,match.side,match.score,hits,match.lines,online.play]]
        })()"""%(t,json.dumps(wire[i])))
        wire[1-i]=packet
        results.append(result)
    if all(a[0] for a in results):break
print('paired final',results)
assert results[0]==results[1] and results[0][0] and results[0][1]>=3
assert results[0][3][0]!=results[0][3][1] and results[0][-1]>0
browser.close()
pw.stop()
