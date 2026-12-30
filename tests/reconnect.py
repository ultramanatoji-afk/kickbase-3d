"""Two game instances, synthetic clock and packet loss, actual pump and channel."""
from harness import page,run,browser,pw,json
h,g=page(),page()
h.evaluate("""()=>{
 navigator.share=async data=>{window.shared=data.url;throw new DOMException('cancel','AbortError')};
 Object.defineProperty(navigator,'clipboard',{value:{writeText:async url=>window.copied=url}})
}""")
run(h,"netSession={room:'sample'};showInvite(netSession)")
share=h.locator('#inviteBox button')
assert share.inner_text()=='招待リンクを共有'
share.evaluate('b=>b.click()')
assert run(h,"!!netSession&&shared===inviteBox.querySelector('input').value&&!window.copied")
h.evaluate("navigator.share=undefined")
share.evaluate('b=>b.click()')
assert run(h,"copied===shared&&new URL(shared).searchParams.get('openExternalBrowser')==='1'")
print('share cancellation and fallback passed')
for i,p in enumerate([h,g]):
 run(p,"""window.t=100;performance.now=()=>t;
 netMode='%s';localSide=%d;netSession={room:'test',subscriptions:[],established:true};
 openLineup();beginOnline();bindChannel(netSession,{});
 window.out=[];sendNet=d=>{out.push(JSON.stringify(d));return true};
 window.step=(packets,ms)=>{
  t+=ms;
  for(const data of packets)netSession.channel.onmessage({data});
  pump(t,ms);
  return [out.splice(0),online.status,online.tick,ballState.phase,!!runningPlay,online.live,halfEnding]
 };true"""%(['host','guest'][i],1-i))
wire=[[],[]]
def step(ms=50,drop=()):
 global wire
 states=[run(p,'step(%s,%d)'%(json.dumps(wire[i]),ms)) for i,p in enumerate((h,g))]
 wire=[[] if i in drop else states[1-i][0] for i in (0,1)]
 return [s[1:] for s in states]
def until(check,n=200):
 for _ in range(n):
  s=step()
  if check(s):return s
 raise AssertionError(s)
def healthy(s):return all(x[0]=='接続済み' for x in s)
def hold(p,label):
 run(p,"dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
 s=until(lambda s:all(x[0]=='再接続中…' for x in s))
 for _ in range(6):assert step(500)==s
 run(p,"dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
 until(healthy)
 print(label,'resumed')
until(healthy)
run(h,"netAction('pitch',[0,120,0])")
until(lambda s:all(x[2]=='pitch' for x in s))
hold(g,'pitch')
until(lambda s:run(g,"ballState.pos.z<10&&ballState.phase==='pitch'"))
run(g,"netAction('swing',[ballState.pos.x,.6])")
until(lambda s:s[0][2]=='hit')
hold(h,'hit')
until(lambda s:all(not x[4] for x in s))
# A second, deterministic infield ball with a runner already on first.
for x in [h,g]:
 run(x,'''online.live=true;online.tick=0;online.observed=new Map();nextPitchAt=0;
  // A completed single already supplied this runner. Never double-book first.
  resetBall();
  if(!runners.length)spawnRunner(basePoints[1].x,basePoints[1].z,1);
  if(runners.length!==1||runners[0].base!==1)throw Error('expected a single runner on first');
  ballState.phase='hit';ballState.active=true;ballState.pos.set(15,4,20);
  ballState.vel.set(0,3,8);ballState.passedMinimum=true;beginRunning();true''')
until(lambda s:all(x[3] for x in s))
hold(g,'running')
until(lambda s:all(not x[4] for x in s))
def same():
 code='[match,count,runs,hits,teams,battingOrders,fieldOrders,settings.innings,online.seed,runners.map(r=>[r.netId,r.base,r.target])]'
 assert run(h,code)==run(g,code)
same()
run(h,"nextPitchAt=gameTime()+800;count.outs=3;updateMatch(gameTime());updateEvents('idle')")
hold(h,'third out')
until(lambda s:run(g,'match.side===1'))
same()
for drop in [(0,),(1,),(0,1)]:
 for i in range(45):
  s=step(500,drop)
  if i==13:paused=s
 assert all(x[0]=='接続切断' for x in s),s
 assert [x[1] for x in s]==[x[1] for x in paused]
 h.locator('#connectionState button').first.evaluate('b=>b.click()')
 until(healthy)
 same()
 print('loss/retry',drop)
run(g,"dispatchEvent(new Event('offline'))")
step()
run(g,"dispatchEvent(new Event('online'))")
until(healthy)
same()
for i in range(40):step(500,(0,1))
g.on('dialog',lambda d:d.accept())
g.locator('#connectionState button').last.evaluate('b=>b.click()')
assert run(g,"!online&&!netSession&&!document.getElementById('connectionState')")
print('offline/online and exit passed')
browser.close()
pw.stop()
