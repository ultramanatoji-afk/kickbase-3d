"""Host clock/physics vs queue pressure. No rendering in this benchmark."""
from harness import run,page,browser,pw
p=page()
session=p.context.new_cdp_session(p)
def heap():
 session.send('HeapProfiler.collectGarbage')
 return session.send('Runtime.getHeapUsage')['usedSize']
run(p,"netMode='host';localSide=0;netSession={room:'test',subscriptions:[]};openLineup();beginOnline();true")
print('post GC JS bytes',heap())
for side,mode in [(0,False),(1,False),(1,True),(0,True),(1,False),(0,False)]:
 print(run(p,"""(()=>{
 online.debug=%s;localSide=%d;
 const times=[],costs={simulate:0,queue:0,events:0};
 const sim=simulate,ev=updateEvents;
 let calls=0;
 simulate=(...args)=>{const t=performance.now();sim(...args);costs.simulate+=performance.now()-t;calls++};
 updateEvents=(...args)=>{const t=performance.now();ev(...args);costs.events+=performance.now()-t};
 const transport=sendNet;
 sendNet=packet=>{
  const t=performance.now();
  const l=online.link;JSON.stringify(packet);
  l.receive({room:'test',n:packet.n,ack:l.id,events:[],time:packet.time},packet.time);
  costs.queue+=performance.now()-t;
 };
 try{
  for(let pitch=0;pitch<120;pitch++){
   resetBall();nextPitchAt=0;online.live=false;
   hostInput('pitch',[0,100,0],1,0);online.awaitStart=false;
   for(let j=0;j<60;j++){
    const start=performance.now();pump(start,STEP);times.push(performance.now()-start)
   }
  }
 }finally{simulate=sim;updateEvents=ev;sendNet=transport}
 times.sort((a,b)=>a-b);
 if(calls!==7200)throw Error('duplicated or lost tick');
 return {side:localSide,debug:online.debug,calls,costs,ms:times.reduce((a,b)=>a+b,0),p95:times[Math.floor(times.length*.95)],max:times.at(-1),queue:online.link.queue.length,history:online.history.length}
})()"""%(str(mode).lower(),side)))
 print('pre GC JS bytes',session.send('Runtime.getHeapUsage')['usedSize'],'post GC JS bytes',heap())
browser.close()
pw.stop()
