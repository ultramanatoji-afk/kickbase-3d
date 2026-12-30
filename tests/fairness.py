from harness import run,page,pw,browser
p=page()
print(run(p,"""(()=>{
 const results=[],limits=[];
 // THREE generates UUIDs using the harness RNG on first allocation. Allocate
 // spare models before reseeding each pair and verify the launch seed itself.
 prepareRunners();
 function start(side,skill,speed,spin,seedValue){
  window.seed=seedValue;online=null;netMode='host';localSide=side;netSession={room:'trial',subscriptions:[]};
  openLineup();beginOnline();Object.assign(batterAbility(),{contact:skill,power:skill});
  Object.assign(fieldAbility(fielders[0]),{pitch:skill,control:skill});
  hostInput('pitch',[0,speed,spin],1,0);
  if(side)incoming({kind:'started',play:1,tick:0});
 }
 for(const skill of [45,75,98])for(const speed of [80,115,155])for(const spin of [-1,0,1])
 for(const offset of [-.45,0,.45])for(const z of [6,8,10]){
  const pair=[],seeds=[];
  for(const side of [0,1]){
   start(side,skill,speed,spin,7777+skill);
   seeds.push(online.seed);
   let input=false;
   for(let i=0;i<1500&&online.live;i++){
    if(!input&&ballState.phase==='pitch'&&ballState.pos.z<=z){
     input=true;
     const value=[ballState.pos.x+offset,.6];
     if(side)incoming({kind:'action',play:1,tick:online.tick,data:{kind:'swing',value,shown:online.tick,at:performance.now()}});
     else netAction('swing',value);
    }
    fixedStep();
   }
   if(!input||online.live)throw Error('unfinished');
   const c=online.contact;
   pair.push([ballState.result,c?.pos,c?.vel,c?.deliberate]);
  }
  if(seeds[0]!==seeds[1])throw Error('seed divergence');
  if(JSON.stringify(pair[0])!==JSON.stringify(pair[1]))throw Error('role divergence');
  results.push(pair[0]);
 }
 for(const delay of [0,6,12,23,24,25,30]){
  start(1,75,100,0,2345);
  online.link.stats.rtt=1000;
  for(let j=0;j<50+delay;j++)fixedStep();
  incoming({kind:'action',play:1,tick:50,data:{kind:'swing',value:[16,.5],shown:50,at:performance.now()}});
  limits.push([delay,ballState.swingAttempted]);
  if(ballState.swingAttempted!==(delay<=24))throw Error('rewind limit');
 }
 return {pairs:results.length,deliberate:results.filter(r=>r[3]).length,miss:results.filter(r=>!r[1]).length,
  foul:results.filter(r=>r[0]==='FOUL').length,limits};
})()"""))
browser.close()
pw.stop()
