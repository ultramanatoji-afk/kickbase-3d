from playwright.sync_api import sync_playwright
from pathlib import Path
import os, threading, http.server, json
root=Path(__file__).resolve().parents[1]
os.chdir(root)
class Handler(http.server.SimpleHTTPRequestHandler):
 def log_message(self,*args): pass
 def do_GET(self):
  if getattr(self.server,'canonical_index',False) and self.path=='/index.html':
   self.send_response(302)
   self.send_header('Location','/')
   self.end_headers()
   return
  super().do_GET()
server=http.server.ThreadingHTTPServer(('127.0.0.1',0),Handler)
threading.Thread(target=server.serve_forever,daemon=True).start()
url=f'http://127.0.0.1:{server.server_port}/'
pw=sync_playwright().start()
browser=pw.chromium.launch(executable_path=os.getenv('CHROME','/usr/bin/chromium'),args=['--allow-loopback-in-peer-connection','--enable-unsafe-swiftshader'])
def page(seed=True,source=None):
 p=browser.new_page(service_workers="block",viewport={'width':640,'height':480})
 p.on('pageerror',lambda e:print(e.stack))
 p.route('https://cdn.jsdelivr.net/**',lambda r:r.fulfill(path=root.parent/'bench'/r.request.url.split('/')[-1],headers={'Access-Control-Allow-Origin':'*','Content-Type':'text/javascript'}))
 html=source or (root/'index.html').read_text()
 pos=html.rindex('requestAnimationFrame(animate);')
 p.route(url,lambda r:r.fulfill(content_type='text/html',body=html[:pos]+'window.game=code=>eval(code);'+html[pos+len('requestAnimationFrame(animate);'):]))
 if seed:p.add_init_script("window.seed=9812;Math.random=()=>((seed=Math.imul(seed,1664525)+1013904223>>>0)/4294967296);crypto.getRandomValues=a=>a.fill(Math.floor(Math.random()*4294967296))")
 p.goto(url)
 p.wait_for_function('!!window.game',timeout=10000)
 if 'function restoreState(' in html:
  run(p,"""(()=>{
   const apply=restoreState;
   window.verified=0;
   restoreState=d=>{
    apply(d);
    const actual=checkpoint();
    for(const key of Object.keys(d)){
     if(key==='wait'&&Math.abs(d.wait-actual.wait)<1e-6)continue;
     if(JSON.stringify(d[key])!==JSON.stringify(actual[key]))throw Error('checkpoint mismatch '+key);
    }
    window.verified++;
   }
  })()""")
 return p
def run(p,code):return p.evaluate('code=>game(code)',code)
