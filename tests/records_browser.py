"""Run with demo-kickbase emulators only. Never target a live Firebase project."""
from harness import browser,pw,run,root,json
source=(root/'index.html').read_text().replace('appSdk.initializeApp(FIREBASE_CONFIG)',"appSdk.initializeApp({apiKey:'demo',projectId:'demo-kickbase',databaseURL:'https://demo-kickbase-default-rtdb.firebaseio.com'})").replace('return {app,auth,authSdk,dbSdk}',"authSdk.connectAuthEmulator(auth,'http://127.0.0.1:9099',{disableWarnings:true});dbSdk.connectDatabaseEmulator(dbSdk.getDatabase(app),'127.0.0.1',9015);return {app,auth,authSdk,dbSdk}")
from harness import Handler
import tempfile,http.server,threading,functools,pathlib
tmp=tempfile.TemporaryDirectory()
base=pathlib.Path(tmp.name)
assert 'connectAuthEmulator' in source and 'connectDatabaseEmulator' in source and 'appSdk.initializeApp(FIREBASE_CONFIG)' not in source
for f in ('profile.mjs','spark.mjs','engine.mjs','vendor','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png','sw.js'):
 (base/f).symlink_to(root/f)
pos=source.rindex('requestAnimationFrame(animate);')
(base/'index.html').write_text(source[:pos]+'window.game=code=>eval(code);'+source[pos+len('requestAnimationFrame(animate);'):])

server=http.server.ThreadingHTTPServer(('127.0.0.1',0),functools.partial(Handler,directory=tmp.name))
threading.Thread(target=server.serve_forever,daemon=True).start()
url='http://127.0.0.1:%d/'%server.server_port
def new():
 p=browser.new_page(viewport={'width':844,'height':390},has_touch=True)
 p.set_default_timeout(16000)
 p.goto(url)

 p.on('dialog',lambda d:d.accept())
 return p
def click(p,label):
 p.locator('#records').get_by_role('button',name=label,exact=True).tap()
def register(p,tower):
 p.tap('#playerProfile')
 click(p,'プレイヤー登録')
 p.locator('#records input:not([type=checkbox])').fill('七')
 selects=p.locator('#records select')
 selects.first.select_option(tower)
 assert selects.nth(1).locator('option').count()==(31 if tower=='A' else 20)
 selects.first.select_option('none')
 assert not selects.nth(1).is_visible()
 selects.first.select_option(tower)
 selects.nth(1).select_option('24')
 selects.last.select_option(tower+'3')
 assert tower+'棟 24階 '+tower+'3' in p.inner_text('#records')
 assert p.evaluate('records.scrollWidth<=records.clientWidth')
 assert p.evaluate('records.querySelector(".editActions").getBoundingClientRect().bottom <= records.getBoundingClientRect().bottom')
 p.screenshot(path='/tmp/registration.png')
 click(p,'保存')
 p.wait_for_selector('#records h3')
 click(p,'閉じる')
 p.tap("#titleCpu");p.tap("#lineupStart")
 assert run(p,"!!cpuSession && !choosingLineup && document.getElementById('lineupScreen').hidden")
 run(p,"restoreTitle();true")
 p.wait_for_function('!!navigator.serviceWorker.controller')
 p.reload()
 p.wait_for_function("document.getElementById('playerProfile').textContent==='七'")
def security(p):
 for path,method in [('users/other','GET'),('totals/other','PUT'),('board/other','PUT'),('owners/other','PUT'),('games/fake/result','PUT')]:
  denied=run(p,"""(async()=>{
   const f=await loadFirebase(),r=f.dbSdk.ref(f.db,'spark1/%s');
   try{if('%s'==='GET')await f.dbSdk.get(r);else await f.dbSdk.set(r,1);return false}
   catch(e){return /permission.denied/i.test(e.message)}
  })()"""%(path,method))
  assert denied,path
 print('private DB rules passed')
h,g=new(),new()
try:
 register(h,'A');register(g,'B')
 n=new();register(n,'A')
 n.tap('#playerProfile');click(n,'登録情報の変更')
 n.locator('#records select').first.select_option('none')
 click(n,'保存');n.wait_for_selector('#records h3')
 assert '居住歴なし' in n.inner_text('#records')
 click(n,'閉じる')
 print('registration, mobile layout, reload OK')
 security(g)
 h.tap('#titleOnline')
 h.wait_for_selector('#inviteBox')
 room=run(h,'netSession.room')
 run(g,'openNetwork('+json.dumps(room)+')')
 for p in [h,g]:p.wait_for_selector('#lineupStart')
 h.select_option('#innings','3')
 for p in [h,g]:
  assert run(p,'netSession.entry')
  p.tap('#lineupStart')
 for p in [h,g]:p.wait_for_function("game('!!online')")
 for _ in range(10):
  for p in [h,g]:run(p,'pump(performance.now(),0);true')
  h.wait_for_timeout(50)
 print('two registered participants OK')
 for p in (h,g,n):
  run(p,'''(async()=>{
   const f=await loadFirebase(),d=f.dbSdk;
   window.testDB={f,d,store:(await import('./spark.mjs')).storeFor(f),
    read:async k=>(await d.get(d.ref(f.db,k))).val(),write:(k,v)=>d.set(d.ref(f.db,k),v),
    denied:async fn=>{try{await fn();return false}catch(e){return /permission.denied/i.test(e.message)}}};
   window.testDB.pid=(await testDB.read('spark1/users/'+f.uid)).pid;
  })()''')
 assert run(n,"testDB.denied(()=>testDB.write('spark1/games/'+%s+'/result',{author:testDB.pid}))"%json.dumps(room))
 assert run(h,'''(async()=>{
  const {f,pid,write,denied}=testDB;
  const small={innings:3,runs:0,pa:9,ab:9,hits:0,doubles:0,hr:0,bb:0,k:9,rbi:0};
  return await denied(()=>write('spark1/users/'+f.uid+'/home/floor',39)) &&
   await denied(()=>write('spark1/games/'+netSession.room+'/result',{author:pid,hash:'a'.repeat(64),mode:'3',a:small,b:{...small,hits:99999,runs:1}}))
 })()''')
 print('outsider and invalid submissions denied')
 run(g,"dispatchEvent(new PageTransitionEvent('pagehide',{persisted:true}))")
 h.wait_for_function("game('!!online.pause')")
 run(g,"dispatchEvent(new PageTransitionEvent('pageshow',{persisted:true}))")
 for _ in range(120):
  if all([run(x,'pump(performance.now(),0);!online.pause') for x in (h,g)]):break
  h.wait_for_timeout(50)
 else:raise AssertionError('reconnect')
 print('registered session resumed')
 # Six halves, final home run. Existing strike calls, game set and guest checkpoint.
 run(h,"""(()=>{
  for(let i=0;i<5;i++){
   for(let n=0;n<9;n++)finalizeCall('STRIKE','test');
   updateMatch(1e10)
  }
  ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult('HOME RUN','test');
  for(let i=0;i<3000&&runningPlay;i++)updateRunning(1/60,i*1000/60);
  if(!match.over)throw Error('game did not end');
  updateEvents("idle");return true;
 })()""")
 for _ in range(150):
  for p in [h,g]:run(p,'pump(performance.now(),0);true')
  if run(g,'match.over'):break
  h.wait_for_timeout(60)
 assert run(g,'match.over&&match.score[1]===1&&teamHits(1)===1')
 if run(h,'localSide===1'):h,g=g,h
 for p in (h,g):
  p.wait_for_function("document.querySelector('#recordNote')?.textContent==='通算成績に反映しました'")
  assert run(p,'''(async()=>{
   const {read,write,denied,f,pid,store}=testDB,id=netSession.room;
   const rows=match.lines.map((line,i)=>line.map((v,j)=>[v,...online.book[i][j].slice(1)]));
   const retry={op:'finish',room:id,result:{innings:3,score:match.score,hits,over:true,rows}};
   if((await store(retry)).status!=='saved')return false;
   rows[0][0][6]=1;
   if((await store(retry)).status!=='conflict')return false;
   const bad=['totals/'+f.uid+'/wins','board/'+pid+'/wins','games/'+id+'/result/a/runs','modes/'+f.uid+'/3/wins'];
   for(const k of bad)if(!await denied(()=>write('spark1/'+k,999)))return false;
   return await denied(()=>write('spark1/used/'+f.uid+'/'+id,null)) &&
     (await read('spark1/totals/'+f.uid)).games===1
  })()''')
 for p in sorted((h,g),key=lambda p:run(p,"netMode==='host'")):
  run(p,"restoreTitle();true")
  p.tap('#playerProfile');click(p,'通算成績')
  p.wait_for_selector("#records .recordsGrid")
  assert '試合\n1' in p.inner_text('#records')
  click(p,'戻る')
 print('real scoring, two submissions and career OK')
 # More signed matches through the real RTDB rules. Data never leaves demo-kickbase.
 def pair(a,b,mode,extra=0,disagree=False):
  key=run(a,"newRoomId()")
  for i,p in enumerate((a,b)):
   run(p,"window.key="+json.dumps(key))
   assert run(p,'''(async()=>{
    const {f,d,write,store}=testDB;
    if(%d===0)await write('kickbaseRooms268/'+key,{host:f.uid,createdAt:d.serverTimestamp()});
    else await write('kickbaseRooms268/'+key+'/guest',f.uid);
    return true;
   })()'''%i)
  for i,p in enumerate((a,b)):
   assert run(p,'''(async()=>{
    const side=%d,innings=%d,rounds=innings+%d;
    const rows=[0,1].map(()=>Array.from({length:rounds},()=>[0,3,0,0,0,0,3,0]));
    rows[1][rounds-1]=[1,1,1,0,1,0,0,0];
    window.report={op:'finish',room:key,result:{rows,score:[0,1],hits:[0,1],over:true,innings}};
    return (await testDB.store({op:'join',room:key,role:side?'guest':'host',side})).eligible
   })()'''%(i,mode,extra))
  run(a,"window.submitted=testDB.store(report);true")
  a.wait_for_function("game(\"testDB.read('spark1/games/'+key+'/result').then(Boolean)\")")
  if disagree:
   run(b,"report.result.rows[0][0][6]=2")
   assert run(b,'testDB.store(report).then(r=>r.status)')=='conflict'
   assert run(b,"testDB.read('spark1/games/'+key+'/agree')") is None
  else:
   assert run(b,'testDB.store(report).then(r=>r.status)')=='saved'
   assert run(a,'submitted.then(r=>r.status)')=='saved'
  run(a,"testDB.write('kickbaseRooms268/'+key,null)")
 pair(h,g,5,1,True)
 for innings in [3,5,7,5]:pair(h,g,innings,1)
 s=run(g,"testDB.store({op:'details'})")
 assert s['stats']['games']==5 and s['stats']['wins']==5 and s['stats']['best']==5
 assert [s['modes'][str(k)]['games'] for k in [3,5,7]]==[2,2,1]
 assert s['rivals'][0]['games']==5
 for k in ['wins','rate','avg','hits','hr','so','best']:
  board=run(g,"testDB.store({op:'ranking',metric:'%s',page:0})"%k)
  assert board['mine']==1 and board['rows'][0]['value']>=board['rows'][-1]['value']
 print('disagreement, extra innings, 3/5/7 splits, all 7 rankings OK')
 click(g,'登録情報の変更')
 g.locator('#records input:not([type=checkbox])').fill('<b>勝</b>')
 click(g,'保存')
 click(g,'ランキング')
 g.wait_for_selector('#records table')
 assert g.locator('#records table b').count()==0
 assert '<b>勝</b>' in g.inner_text('#records table')
 click(g,'戻る');click(g,'登録情報の変更')
 g.uncheck('#records input[type=checkbox]');click(g,'保存')
 click(g,'ランキング');g.wait_for_selector('#records table')
 assert '<b>勝</b>' not in g.inner_text('#records table')
 click(g,'戻る');click(g,'アカウント削除')
 g.wait_for_selector('#records',state='hidden')
 print('rename, opt-out, deletion OK')
 # A registered player must be able to drill without creating records,
 # publishing ranking values, or adding a pending offline CPU report.
 cards_before=run(n,"testDB.store({op:'cards'})")
 n.tap('#titleLearn')
 for _ in range(3):n.tap('#lessonSkip')
 for _ in range(9):n.tap('#lessonAction')
 assert run(n,"""(()=>{
  let t=performance.now();
  for(let i=0;i<240;i++){t+=1000/60;simulate(1/60,t)}
  return count.outs===1&&!cpuSession&&!matchBook()&&document.querySelector('#instruction').textContent.includes('OUT!');
 })()""")
 n.tap('#lessonAction')
 n.wait_for_selector('#titleScreen')
 assert run(n,"!Object.keys(localStorage).some(k=>k.startsWith('kb.completed.'))")
 assert run(n,"testDB.store({op:'cards'})")==cards_before
 print('registered practice excluded from career and leaderboard cards OK')
 n.tap('#titleCpu');n.tap('#lineupStart')
 assert run(n,"match.score[localSide]=99;hits[localSide]=99;restoreTitle();!cpuSession&&!Object.keys(localStorage).some(k=>k.startsWith('kb.completed.'))")
 n.tap('#titleCpu');n.select_option('#innings','3');n.tap('#lineupStart')
 assert run(n,"!!cpuSession && !Object.keys(localStorage).some(k=>k.startsWith('kb.completed.'))")
 n.context.set_offline(True)
 assert run(n,"""(()=>{
  for(let i=0;i<5;i++){
   for(let j=0;j<9;j++)finalizeCall('STRIKE','test');
   updateMatch(1e10)
  }
  ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult('HOME RUN','test');
  for(let i=0;i<3000&&runningPlay;i++)updateRunning(1/60,i*1000/60);
  const key=Object.keys(localStorage).find(k=>k.startsWith('kb.completed.'));
  window.savedCPU=JSON.parse(localStorage.getItem(key));return match.over&&!!savedCPU
 })()""")
 n.context.set_offline(False)
 n.wait_for_function("!Object.keys(localStorage).some(k=>k.startsWith('kb.completed.'))")
 assert run(n,"""(async()=>{
  const {store,denied,write,pid}=testDB;
  await store(savedCPU);
  const cards=await store({op:'cards'});
  return cards.cpu3.games===1&&cards.cpuall.games===1&&cards.cpu3.so.v>0&&
   await denied(()=>write('spark1/cards/'+pid+'/cpu3/games',77))
 })()""")
 print('CPU offline completion, resume and dedup OK')
 for mode in [5,7]:
  assert run(n,'''(async()=>{
   const innings=%d,rounds=innings+1;
   const rows=[0,1].map(()=>Array.from({length:rounds},()=>[0,3,0,0,0,0,3,0]));
   rows[1][rounds-1]=[1,1,1,0,1,0,0,0];
   const q={...savedCPU,side:1,id:'cpu'+crypto.randomUUID().replaceAll('-',''),
    result:{innings,over:true,rows,hits:[0,1],score:[0,1]}};
   const {store,write,denied,pid,f}=testDB;
   await store(q);await store(q);
   const cards=await store({op:'cards'}),v=cards['cpu'+innings];
   const bad={...q,pid:'0'.repeat(32)};
   let refused=false;try{await store(bad)}catch{refused=true}
   return refused&&v.games===1&&v.wins===1&&v.hr.v===1&&v.so.v===3*rounds&&
    await denied(()=>write('spark1/current/'+f.uid+'/hits',999999))
  })()'''%mode)
 print('CPU extras, walkoff, foreign owner and invalid values OK')
 run(n,"restoreTitle();true")
 n.tap('#playerProfile');click(n,'最高記録')
 n.wait_for_selector('#records .recordsGrid')
 assert '最多得点' in n.inner_text('#records')
 n.locator('[aria-label="対戦形式"]').select_option('cpu')
 n.locator('#records [aria-label="規定回数"]').select_option('3')
 assert 'CPU 3回' in n.inner_text('#records')
 assert n.evaluate('records.scrollWidth<=records.clientWidth')
 click(n,'戻る');click(n,'ランキング')
 n.locator('[aria-label="種類"]').select_option('records')
 n.wait_for_selector('#records table')
 assert '達成日' in n.inner_text('#records')
 assert n.evaluate('records.scrollWidth<=records.clientWidth')
 click(n,'戻る');click(n,'閉じる')
 # Seed only a loopback demo namespace, never a configured Firebase host.
 import urllib.request
 uid=run(n,'testDB.f.uid')
 legacy=dict(games=6,wins=4,best=3,streak=1,hits=39)
 req=urllib.request.Request('http://127.0.0.1:9015/spark1.json?ns=demo-kickbase-default-rtdb',method='PATCH',
    data=json.dumps({'totals/'+uid:legacy,'modes/'+uid+'/5':legacy}).encode(),
    headers={'Authorization':'Bearer owner','Content-Type':'application/json'})
 with urllib.request.urlopen(req) as resp:assert resp.status==200
 assert run(n,"""(async()=>{
  const {store,read,f,pid,write,denied}=testDB;
  await store({op:'me'});await store({op:'me'});
  const cards=await store({op:'cards'});
  return cards.netall.games===6&&cards.net5.wins===4&&cards.net5.best===3&&
   !cards.net5.hits&&(await read('spark1/totals/'+f.uid)).hits===39&&
   await denied(()=>write('spark1/cards/'+pid+'/net5/best',90))
 })()""")
 print('idempotent legacy migration without synthetic records OK')
 assert run(n,"testDB.store({op:'edit',listed:false,name:'七',home:{tower:'none'}}).then(()=>true)")

 assert run(n,'''(async()=>{
  const {f,d,denied,write}=testDB;
  await f.authSdk.signOut(f.auth);
  return await denied(()=>write('spark1/users/'+f.uid+'/name','x'));
 })()''')
 print('unauthenticated writes denied')
 # Synthetic data only on the throwaway emulator: move one player below the fold.
 for index in range(20):
  assert run(n,'''(async()=>{
   const f=await loadFirebase(),d=f.dbSdk,store=(await import('./spark.mjs')).storeFor(f);
   const info=await store({op:'register',name:'test'+%d,home:{tower:'none'},listed:true});
   window.testDB={f,d,store,write:(k,v)=>d.set(d.ref(f.db,k),v)};
   return info===undefined;
  })()'''%index)
  pair(h,n,3)
  run(n,'testDB.f.authSdk.signOut(testDB.f.auth)')
 first=run(h,"testDB.store({op:'ranking',metric:'wins',page:0})")
 second=run(h,"testDB.store({op:'ranking',metric:'wins',page:1})")
 assert len(first['rows'])==20 and first['mine']==21 and first['more']
 assert second['rows'][0]['self'] and second['rows'][0]['rank']==21
 assert all(row['rank']==1 for row in first['rows'])
 print('21 registered users, ties and off-page rank OK')
finally:
 browser.close()
 pw.stop()
