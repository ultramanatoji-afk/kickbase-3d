"""Exercise the lab host's index.html redirect on the first disconnected navigation."""
from harness import server,browser,pw,url
server.canonical_index=True
p=browser.new_page(has_touch=True,viewport={'width':844,'height':390})
p.goto(url)
p.wait_for_function("!!navigator.serviceWorker.controller")
assert p.evaluate("caches.match('./index.html').then(r=>r.redirected)")
p.context.set_offline(True)
for target in ('','index.html'):
 p.goto(url+target)
 p.tap('#titleLearn')
 p.wait_for_selector('#fieldGuide')
 p.tap('#lessonSkip')
 p.tap('#lessonSkip')
 p.wait_for_selector('#aimSlider')
 p.tap('#lessonSkip')
 p.wait_for_selector('#oneHandPad')
 p.tap('#lessonEnd')
 p.wait_for_selector('#titleScreen')
print('redirected offline shell, lesson, skip, exit OK')
browser.close()
pw.stop()
