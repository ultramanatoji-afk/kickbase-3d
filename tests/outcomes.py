"""Plays, scorebook, banners, permanent calls and the actual guest boundary handler."""
from harness import browser, pw, page, run, json

g=page()
run(g,"netMode='guest';localSide=1;netSession={room:'verify',subscriptions:[]};openLineup();beginOnline();true")
for mode in ('cpu','host'):
 h=page()
 h.click('#titleCpu')
 h.click('#lineupStart')
 if mode=='host':
  run(h,"netMode='host';netSession={room:'verify',subscriptions:[]};beginOnline();true")
 states=run(h,"""(()=>{
 const states=[],b=ballState;
 const begin=(outs=0)=>{
  resetMatch();choosingLineup=false;
  if(online)online.book=[[],[]];else cpuSession={book:[[],[]]};
  count.outs=outs;
 };
 const hit=()=>{
  Object.assign(b,{active:true,phase:'hit',passedMinimum:true,fairLocked:true,groundTouched:true});
  b.pos.set(40,.42,34);b.vel.set(0,0,0);beginRunning();
  return runningPlay;
 };
 const settle=()=>{for(let i=1;i<=1200&&runningPlay;i++)updateRunning(1/60,gameTime()+i*1000/60);
  if(runningPlay)throw Error('unfinished')};
 const expect=(name,label,h,pa=1)=>{
  updateHud();
  const line=matchBook()[0][0]||[];
  const call=document.querySelector('#call').textContent,center=document.querySelector('#resultFlash.show')?.textContent;
  if(call!==label||center!==label||hits[0]!==h||match.order[0]!==pa||(line[1]||0)!==pa||(line[2]||0)!==h||
     +document.querySelector('#scoreTable tr:nth-child(2) th:last-child').textContent!==h)
     throw Error(JSON.stringify([name,label,call,center,line,hits,match.order]));
  states.push({name,label,h,state:online?JSON.parse(JSON.stringify(checkpoint())):null});
 };
 const runTo=(r,base)=>{
  r.target=base;
  for(let i=0;i<800&&r.base!==base;i++)stepRunner(r,1/60,i*1000/60);
  if(r.base!==base)throw Error('base');
 };
 for(const [name,flag,extra,third,label,h] of [
  ['single','',false,false,'HIT!',1],['error','error',false,false,'ERROR!',0],
  ['choice','choice',false,false,'SAFE!',0],['extra','',true,false,'OUT!',1],
  ['extra error','error',true,false,'OUT!',0],['third','',true,true,'OUT!',1],
  ['third error','error',true,true,'OUT!',0],['third FC','choice',true,true,'OUT!',0]]){
   begin(third?2:0);
   const play=hit(),r=play.batter;
   if(flag)play[flag]=true;
   runTo(r,1);holdBall(fielders[1]);
   if(extra){changeRun(1);stepRunner(r,1/60,1);retireRunner(r,'タッチアウト')}
   if(third)updateMatch(gameTime());else closeFieldPlay();
   scoreField(play);closeFieldPlay();
   expect(name,label,h);
   if(third){
    updateMatch(nextPitchAt-1);expect(name+' held',label,h);
    updateMatch(nextPitchAt+1);
    if(match.side!==1||hits[0]!==h||b.result!=='CHANGE')throw Error('change');
   }
 }
 begin();let play=hit();holdBall(fielders[0]);checkBase(1,fielders[1],play.batter);
 closeFieldPlay();expect('force at first','OUT!',0);
 for(const slow of [true,false])for(const flag of ['','error','choice']){
  begin();const prior=spawnRunner(basePoints[1].x,basePoints[1].z,1);
  const p=hit();
  b.pos.set(46.6,.42,36);
  if(!inSecondPocket(b.pos))throw Error('not in recess');
  if(flag)p[flag]=true;
  if(slow){
   b.vel.set(1.4,0,0);
   for(let i=0;i<11;i++)updateBall(1/60,gameTime()+i*1000/60);
   if(!b.active||hits[0])throw Error('premature award');
   for(let i=11;i<14;i++)updateBall(1/60,gameTime()+i*1000/60);
  }else updateBall(1/60,gameTime());
  finishStoppedHit();scoreField(p);
  if(!b.reason.includes('空洞')||!p.resolved||p.batter.target!==1||prior.target!==2)throw Error('recess '+b.reason);
  settle();expect('pocket '+flag+' '+slow,'HIT!',1);
 }
 for(const height of [.42,2]){
  begin();hit();b.pos.set(46.6,height,36);b.vel.set(-18,0,0);
  updateBall(1/60,gameTime());
  if(!b.active||hits[0]||b.pocketSlowTime)throw Error('passing ball');
 }
 begin();play=hit();play.error=true;b.pos.set(15,.42,20);finishHitResult('SINGLE','recovery');
 settle();expect('outside pocket','ERROR!',0);
 begin();hit();registerFoul('foul');expect('foul','FOUL!',0,0);
 begin();finalizeCall('STRIKE','looking');expect('strike','STRIKE',0,0);
 finalizeCall('STRIKE','looking');finalizeCall('STRIKE','swing');
 expect('strikeout','OUT!',0);if(matchBook()[0][0][6]!==1)throw Error('K');
 begin();finalizeCall('BALL','low');expect('ball','BALL',0,0);
 for(let i=0;i<3;i++)finalizeCall('BALL','low');settle();expect('walk','WALK',0);
 if(matchBook()[0][0][5]!==1)throw Error('BB');
 begin();hit();finishHitResult('HOME RUN','zone');settle();expect('home run','HOME RUN!',1);
 begin();const double=hit();finishHitResult('2BH','zone');settle();expect('double','2BASE HIT!',1);
 // A zone double is dead. The first legal attempt at third is on the next batter's play.
 const next=hit();holdBall(fielders[0]);next.choice=true;retireRunner(double.batter,'走者アウト');
 runTo(next.batter,1);closeFieldPlay();updateHud();
 if(hits[0]!==1||matchBook()[0][0][3]!==1||document.querySelector('#call').textContent!=='OUT!'||
    document.querySelector('#resultFlash').textContent!=='OUT!')throw Error('double then retirement '+JSON.stringify([hits,matchBook(),b.result]));
 return states
 })()""")
 if mode=='host':
  for case in states:
   actual=run(g,"""(()=>{
    incoming({kind:'boundary',play:online.play,data:%s});updateHud();
    return [document.querySelector('#call').textContent,document.querySelector('#resultFlash.show')?.textContent,hits[0]]
   })()"""%json.dumps(case['state']))
   assert actual==[case['label'],case['label'],case['h']],(case['name'],actual)
 print(mode,len(states),'decisions, passing balls and double then out OK')
 h.close()
g.close()
browser.close()
pw.stop()
