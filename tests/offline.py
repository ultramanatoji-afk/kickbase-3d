"""Exercise the lab host's index.html redirect on the first disconnected navigation."""
from harness import server,browser,pw,url
server.canonical_index=True
p=browser.new_page(has_touch=True,viewport={'width':844,'height':390})
p.goto(url)
p.wait_for_function("!!navigator.serviceWorker.controller")
assert p.evaluate("caches.match('./index.html').then(r=>r.redirected)")
p.context.set_offline(True)
p.tap('#playerProfile')
p.get_by_role('button',name='登録画面の見本').tap()
p.locator('#records select').first.select_option('A')
assert p.locator('#records select').nth(1).locator('option').count()==31
assert p.locator('#records input:not([type=checkbox])').is_disabled()
assert p.get_by_role('button',name='保存').count()==0
p.locator('#records header button').tap()
for target in ('','index.html'):
 p.goto(url+target)
 p.tap('#titleLearn')
 p.wait_for_selector('#fieldGuide')
 p.tap('#lessonSkip')
 for _ in range(3): p.tap('#lessonAction')
 p.wait_for_selector('#aimSlider')
 p.tap('#lessonSkip')
 for _ in range(6): p.tap('#lessonAction')
 p.wait_for_selector('#oneHandPad')
 p.tap('#lessonEnd')
 p.wait_for_selector('#titleScreen')
print('redirected offline shell, lesson, skip, exit OK')
from start_ui import start
start(p,1,5)
browser.close()
pw.stop()
