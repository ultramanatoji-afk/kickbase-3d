"""Opt-in: real anonymous Firebase rooms. Test both exit directions without reloading."""
from harness import browser,pw,page,run,json
h,g=page(False),page(False)
for p in (h,g):
 p.on('dialog',lambda dialog:dialog.accept())
 p.evaluate('window.originalPage=true')
try:
 for n,leaver in [(3,g),(5,h),(7,g)]:
  run(h,'openNetwork()')
  room=run(h,'netSession.room')
  run(g,'openNetwork('+json.dumps(room)+')')
  for p in (h,g):p.wait_for_selector('#lineupStart')
  assert g.is_disabled('#innings')
  h.select_option('#innings',str(n))
  g.wait_for_function("document.getElementById('innings').value==='%s'"%n)
  if n==3:
   g.click('#lineupHome')
  else:
   for p in (g,h):p.click('#lineupStart')
   for p in (g,h):
    p.wait_for_function("game('!!online')")
    assert run(p,'settings.innings')==n
   if n==5:
    for p in (h,g):run(p,'closeDirect(netSession);netSession.rtcDisabled=true;true')
    run(g,'netSession.fb.dbSdk.goOffline(netSession.fb.db);true')
   run(h,"""ballState.phase='hit';ballState.active=true;beginRunning();finishHitResult('HOME RUN','test');
   for(let i=0;i<2000&&runningPlay;i++)updateRunning(1/60,i);updateHud();emit('boundary',checkpoint());true""")
   if n==5:
    run(h,'pump(performance.now(),0);true')
    g.wait_for_timeout(1000)
    assert run(g,'teamHits(0)===0')
    run(g,'netSession.fb.dbSdk.goOnline(netSession.fb.db);true')
   for i in range(150):
    for p in (h,g):run(p,"pump(performance.now(),0);true")
    if run(g,'teamHits(0)===1'):break
    g.wait_for_timeout(40)
   a,b=[run(p,"[teamHits(0),hits,match.score,scoreTableHTML()]") for p in (h,g)]
   assert a==b and a[0]==1
   for p in (h,g):assert run(p,'updateHud();document.getElementById("call").textContent')=='HOME RUN!'
   leaver.click('#newMatch')
  for p in (h,g):
   p.wait_for_selector('#titleScreen',timeout=12000)
   assert run(p,'window.originalPage&&!netSession&&!online&&!conn')
  print('room',n,'leave', 'host' if leaver==h else 'guest','OK')
finally:
 for p in (g,h):run(p,'if(netSession)restoreTitle();true')
 browser.close()
 pw.stop()
