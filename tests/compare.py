"""Run from a checkout containing the public e5c19ce commit."""
from harness import page,run,browser,pw
import subprocess,statistics,math,sys
def summarize(v):
 return dict(mean=round(statistics.mean(v),3),median=round(statistics.median(v),3),p95=round(sorted(v)[math.ceil(.95*len(v))-1],3),maximum=round(max(v),3))
versions=('v4.0.0','worktree','worktree','v4.0.0','v4.0.0','worktree') if '--stable' in sys.argv else ('e5c19ce','7fed4c0','worktree','worktree','7fed4c0','e5c19ce','7fed4c0','e5c19ce','worktree')
if '--team' in sys.argv:versions=('ece6653','worktree','worktree','ece6653','ece6653','worktree')
if '--records' in sys.argv:versions=('61113eb','worktree','worktree','61113eb','61113eb','worktree')
for version in versions:
 source=subprocess.check_output(['git','show',version+':index.html']).decode() if version!='worktree' else None
 p=page(source=source)
 if version=='7fed4c0':
  source=source.replace("'./engine.mjs?v=4.0.0-dev'","'data:text/javascript;base64,"+__import__('base64').b64encode(subprocess.check_output(['git','show','7fed4c0:engine.mjs'])).decode()+"'")
  p.close();p=page(source=source)
 if '--fixed-stage' in sys.argv:
  p.add_style_tag(content='#stage{flex:none!important;height:180px!important}')
 data=run(p,"""(async()=>{
  document.querySelector('#titleCpu').click();document.querySelector('#lineupStart').click();
  resize();const cpu=[],frames=[],renders=[];
  for(let j=0;j<30;j++){
   resetBall();nextPitchAt=0;startPitch();let start=performance.now();
   for(let i=0;i<60;i++){let now=windupStart+i*1000/60;updatePitcherAnim(now);updateBall(1/60,now)}
   cpu.push(performance.now()-start);
  }
  let prev=0;
  for(let i=0;i<36;i++){
   const now=await new Promise(requestAnimationFrame);
   if(i>=6)frames.push(now-prev);
   prev=now;
   const t=performance.now();renderer.render(scene,camera);
   if(i>=6)renders.push(performance.now()-t);
  }
  resetMatch();netMode='host';localSide=0;netSession={room:'bench',subscriptions:[]};beginOnline();
  let bytes=0,packets=0;
  function record(packet){bytes+=new TextEncoder().encode(JSON.stringify(packet)).length;packets++}
  const costs=[];
  if(typeof initEngine==='function'&&online?.link){
   hostInput('pitch',[0,100,0],1,0);
   for(let i=0;i<60;i++){
    const t=performance.now();fixedStep();costs.push(performance.now()-t);
    const l=online.link,d=l.packet(i*1000/60);
    if(d){record(d);l.receive({room:'bench',subscriptions:[],n:i+1,ack:l.id,time:i*1000/60,events:[]},i*1000/60)}
   }
  }else{
   sendNet=record;applyAction('pitch',[0,100,0],1);
   for(let i=0;i<60;i++){
    let now=windupStart+i*1000/60,t=performance.now();
    updateKickerAnim(now);sampleKickerMotion(now);updatePitcherAnim(now);updateBall(1/60,now);
    updateRelay(1/60,now);updateRunning(1/60,now);updateMatch(now);updateOpponent(now);
    costs.push(performance.now()-t);
    if(i%3===0)sendSnapshot();
   }
  }
  return {cpu,frames,renders,costs,bytes,packets,width:canvas.width,height:canvas.height};
 })()""")
 print(version,'fps',round(1000/statistics.mean(data['frames']),2))
 for k,v in data.items():print(k,summarize(v) if isinstance(v,list) else v)
 p.close()
browser.close()
pw.stop()
