"""Verify a real pitch or pad release, not just the always-present canvas."""
def start(p,side,n):
 p.tap('#titleCpu')
 p.select_option('#innings',str(n))
 p.select_option('#firstChoice',str(side))
 p.tap('#lineupStart')
 p.wait_for_function("document.querySelector('#lineupScreen').hidden && !document.querySelector('#app').inert",timeout=6000)
 if side:
  p.tap('#pitchBtn',timeout=8000)
 p.wait_for_function("['ボール接近中','KICK OK'].includes(document.querySelector('#timingLabel').textContent)",timeout=18000)
 if not side:
  p.tap('#oneHandPad',timeout=5000)
  p.wait_for_function("['SWING','KICKED','RESULT'].includes(document.querySelector('#timingLabel').textContent)",timeout=6000)
 print('CPU UI pass',side,n,flush=True)

def matrix(browser,url):
 for side in (0,1):
  for n in (3,5,7):
   p=browser.new_page(viewport={'width':844,'height':390},has_touch=True,service_workers='block')
   errors=[]
   p.on('pageerror',lambda e:errors.append(e.name))
   if n!=3:
    p.add_init_script("localStorage.setItem('kb.registered.v1','1')")
    p.route('https://**',lambda r:r.abort())
   if n==5:
    p.route('**/profile.mjs*',lambda r:r.fulfill(content_type='text/javascript',body='export function mountProfile(){return {registered:()=>true}}'))
   p.goto(url)
   if n==7:p.wait_for_selector('#records',state='attached')
   start(p,side,n)
   assert not errors,errors
   p.close()

if __name__=='__main__':
 from harness import browser,pw,url
 matrix(browser,url)
 browser.close();pw.stop()
