"""Install v4.7.3 on one origin, update its active worker, then relaunch offline."""
import os, http.server, threading, subprocess
from pathlib import Path
from playwright.sync_api import sync_playwright
from start_ui import start
old='v4.7.3'
new='worktree'
names='index.html sw.js engine.mjs spark.mjs profile.mjs vendor/three.core.js vendor/three.module.js manifest.webmanifest icon-180.png icon-192.png icon-512.png'.split()
files={old:{f:subprocess.check_output(['git','show',old+':'+f]) for f in names},
       new:{f:Path(f).read_bytes() for f in names}}
class Server(http.server.BaseHTTPRequestHandler):
 def log_message(self,*a):pass
 def do_GET(self):
  f=self.path.split('?')[0].removeprefix('/kickbase-3d/') or 'index.html'
  if f not in names:
   self.send_error(404)
   return
  body=files[version][f]
  self.send_response(200)
  self.send_header('Content-type',{'js':'text/javascript','mjs':'text/javascript','html':'text/html; charset=utf-8','png':'image/png','webmanifest':'application/manifest+json'}[f.split('.')[-1]])
  self.send_header('Content-Length',str(len(body)))
  self.end_headers()
  self.wfile.write(body)
version=old
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Server)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/kickbase-3d/'
with sync_playwright() as pw:
 b=pw.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),args=['--enable-unsafe-swiftshader'])
 p=b.new_page(viewport={'width':844,'height':390},has_touch=True)
 errors=[]
 p.on('pageerror',lambda e: errors.append(e.name))
 for version,tag in [(old,'4.7.3'),(new,'4.8.0-dev')]:
  p.goto(url)
  p.wait_for_function("navigator.serviceWorker.controller!==null")
  p.wait_for_function("tag=>caches.keys().then(keys=>keys.length===1 && keys[0]==='kickbase-shell-'+tag+'-icon7')",arg=tag)
  assert p.title().endswith('v'+tag)
  assert p.locator('meta[name=app-version]').get_attribute('content')==tag
  import time
  for i in range(120):
   keys=p.evaluate('async()=>await caches.keys()')
   if keys==['kickbase-shell-'+tag+'-icon7']:
    p.wait_for_timeout(300)
    if p.evaluate('async()=>await caches.keys()')==keys:break
   p.wait_for_timeout(150)
  else:raise AssertionError(keys)
  print(p.title(),keys)
  for asset in ['profile.mjs','spark.mjs','engine.mjs']:
   assert p.evaluate("async url=>!!(await caches.match(url))", './'+asset+'?v='+tag)
  assert len(p.evaluate('async key=>(await (await caches.open(key)).keys()).map(x=>x.url)',keys[0]))>=10
 p.context.set_offline(True)
 p.goto(url+'index.html')
 assert p.title().endswith('v4.8.0-dev')
 # Traverse the complete course from the upgraded, disconnected app shell.
 p.tap('#titleLearn')
 for step,size in enumerate((5,7,9,10),1):
  for i in range(1,size+1):
   assert p.get_attribute('body','data-lesson')==str(step)
   assert p.inner_text('#lessonPage')==f'{i} / {size}'
   p.tap('#lessonAction')
 p.wait_for_selector('#titleScreen')
 print('31 pages from offline PWA cache OK')
 start(p,1,7)
 assert not errors,errors
 print('PWA upgrade, offline CPU launch and pitch passed')
 b.close()
server.shutdown()
