from harness import browser, pw, page, run, json
# Opt-in integration. Only create a fresh invitation and remove that private room.
p=page(False)
q=page(False)
try:
 run(p,'openNetwork()')
 assert run(p,'!!netSession?.created'),run(p,"document.getElementById('titleStatus').textContent")
 room=run(p,'netSession.room')
 run(q,'openNetwork('+json.dumps(room)+')')
 for x in [p,q]:
  x.wait_for_function("game('!!netSession?.established')",timeout=15000)
  run(x,'readyOnline()')
 for x in [p,q]:
  x.wait_for_function("game('!!online')",timeout=15000)
  run(x,'closeDirect(netSession);netSession.rtcDisabled=true;true')
 defender=p if run(p,'localSide') else q
 run(defender,"netAction('pitch',[8,130,0])")
 for i in range(200):
  for x in [p,q]:
   run(x,'pump(performance.now(),50);true')
  if all(run(x,"online.play===1&&!online.live&&online.link.queue.length===0") for x in [p,q]):break
  p.wait_for_timeout(50)
 a,b=[run(x,"[online.play,online.live,match,count,ballState.result,online.link.stats.route]") for x in [p,q]]
 print(a,b)
 assert a==b and a[0]==1 and not a[1] and a[-1]=='firebase'
finally:
 for x in [q,p]:
  print(run(x,"document.getElementById('titleStatus').textContent"))
  run(x,"if(netSession)stopSignaling(netSession);true")
 run(p,"netSession?.created?netSession.fb.dbSdk.remove(path(netSession)):null")
 browser.close()
 pw.stop()
