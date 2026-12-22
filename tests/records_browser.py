"""Run with demo-kickbase emulators only. Never target a live Firebase project."""
from harness import browser,pw,run,root,json
from urllib.request import Request,urlopen

api='http://127.0.0.1:5001/demo-kickbase/asia-southeast1/playerRecords'
db='http://127.0.0.1:9015/'
source=(root/'index.html').read_text().replace('appSdk.initializeApp(FIREBASE_CONFIG)',"appSdk.initializeApp({apiKey:'demo',projectId:'demo-kickbase',databaseURL:'https://demo-kickbase-default-rtdb.firebaseio.com'})").replace('return {app,auth,authSdk,dbSdk}',"authSdk.connectAuthEmulator(auth,'http://127.0.0.1:9099',{disableWarnings:true});dbSdk.connectDatabaseEmulator(dbSdk.getDatabase(app),'127.0.0.1',9015);return {app,auth,authSdk,dbSdk}")
module=(root/'profile.mjs').read_text().replace('https://asia-southeast1-kickbase-ds-tower.cloudfunctions.net/playerRecords',api)
from harness import Handler
import tempfile,http.server,threading,functools,pathlib
tmp=tempfile.TemporaryDirectory()
base=pathlib.Path(tmp.name)
assert 'connectAuthEmulator' in source and 'connectDatabaseEmulator' in source and api in module
for f in ('engine.mjs','vendor','manifest.webmanifest','icon-180.png','icon-192.png','icon-512.png','sw.js'):
 (base/f).symlink_to(root/f)
pos=source.rindex('requestAnimationFrame(animate);')
(base/'index.html').write_text(source[:pos]+'window.game=code=>eval(code);'+source[pos+len('requestAnimationFrame(animate);'):])
(base/'profile.mjs').write_text(module)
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
 p.locator('#records input').fill('七')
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
 p.screenshot(path='/tmp/registration.png')
 click(p,'保存')
 p.wait_for_selector('#records h3')
 click(p,'閉じる')
 p.wait_for_function('!!navigator.serviceWorker.controller')
 p.reload()
 p.wait_for_function("document.getElementById('playerProfile').textContent==='七'")
def security(p):
 for path,method in [('recordsV1/homes','GET'),('recordsV1/stats','PUT'),('recordsV1/names','PUT'),('recordsV1/owners','PUT'),('recordsV1/profiles','GET'),('recordLimits','PUT')]:
  denied=run(p,"""(async()=>{
   const f=await loadFirebase(),r=f.dbSdk.ref(f.db,'%s');
   try{if('%s'==='GET')await f.dbSdk.get(r);else await f.dbSdk.set(r,1);return false}
   catch(e){return /permission.denied/i.test(e.message)}
  })()"""%(path,method))
  assert denied,path
 print('private DB rules passed')
h,g=new(),new()
try:
 register(h,'A');register(g,'B')
 print('registration, mobile layout, reload OK')
 security(g)
 assert json.load(urlopen(Request(db+'recordsV1/names.json?ns=demo-kickbase-default-rtdb',headers={'Authorization':'Bearer owner'})))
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
  p.wait_for_function("document.querySelector('#recordNote')?.textContent.includes('反映')")
  run(p,"restoreTitle();true")
  p.tap('#playerProfile');click(p,'通算成績')
  assert '試合\n1' in p.inner_text('#records')
  click(p,'戻る')
 print('real scoring, two submissions and career OK')
 click(g,'プレイヤー名の変更')
 g.locator('#records input').fill('<b>勝</b>')
 click(g,'保存')
 click(g,'ランキング')
 g.wait_for_selector('#records table')
 assert g.locator('#records table b').count()==0
 assert '<b>勝</b>' in g.inner_text('#records table')
 click(g,'戻る');click(g,'アカウント引き継ぎ');click(g,'コードを発行')
 g.wait_for_function('records.querySelector("code").textContent.length===32')
 code=g.inner_text('#records code')
 n=new();n.tap('#playerProfile');click(n,'アカウント引き継ぎ')
 n.locator('#records input').fill(code)
 click(n,'引き継ぐ');click(n,'通算成績')
 assert '勝利\n1' in n.inner_text('#records')
 g.reload();g.tap('#playerProfile');g.get_by_text('プレイヤー登録',exact=True).wait_for()
 click(n,'戻る');click(n,'アカウント削除')
 n.wait_for_selector('#records',state='hidden')
 print('safe rename, ranking, transfer, revocation and deletion passed')
finally:
 browser.close()
 pw.stop()
