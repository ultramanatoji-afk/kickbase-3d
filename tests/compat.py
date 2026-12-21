from harness import browser,pw,url,root
import sys
kind=sys.argv[1]
if kind!='chromium':
 browser.close()
 browser=getattr(pw,kind).launch(headless=False)
for w,h in [(390,844),(1024,768),(844,390)]:
 p=browser.new_context(viewport={'width':w,'height':h},has_touch=True).new_page()
 p.on('pageerror',lambda e:print('script error',e.message))
 p.route('https://cdn.jsdelivr.net/**',lambda r:r.fulfill(path=root.parent/'bench'/r.request.url.split('/')[-1],headers={'Access-Control-Allow-Origin':'*','Content-Type':'text/javascript'}))
 p.goto(url+'?room='+'4d42'+'0'*28+'&v=2.9.2')
 p.wait_for_function("document.querySelector('#titleStatus').textContent.includes('旧バージョン')",timeout=15000)
 p.locator("#titleLearn").tap()
 p.locator("#lessonSkip").tap()
 p.locator("#oneHandPad").tap()
 p.locator("#lessonEnd").tap()
 p.locator('#titleCpu').tap()
 p.locator('#lineupStart').tap()
 p.wait_for_function("!!document.querySelector('canvas')&&document.body.dataset.role==='attack'")
 p.locator('#oneHandPad').tap(timeout=10000)
 cover=p.context.new_page()
 cover.bring_to_front()
 p.wait_for_timeout(600)
 p.bring_to_front()
 p.wait_for_function("['ボール接近中','KICK OK'].includes(document.querySelector('#timingLabel').textContent)",timeout=15000)
 print(kind,w,h,'touch, CPU, page focus, version gate pass')
 p.context.close()
browser.close()
pw.stop()
