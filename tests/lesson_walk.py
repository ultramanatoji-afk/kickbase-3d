"""Walk all 31 pages with real RAF, the stock module and touch/pointer inputs."""
from harness import browser, url, pw
from pathlib import Path
import os, sys, time

out=Path(os.getenv('CAPTURES','/tmp/kickbase-guide'))
out.mkdir(parents=True,exist_ok=True)
video={'record_video_dir':out,'record_video_size':dict(width=844,height=390)} if os.getenv('RECORD') else {}
p=browser.new_page(viewport={'width':844,'height':390},has_touch=True,**video)
p.set_default_timeout(30000)
errors=[]
p.on('pageerror',lambda e:errors.append(e.message))
p.goto(sys.argv[1] if len(sys.argv)>1 else url)
def tap(id):
 p.tap('#'+id)
def shot(name):
 p.screenshot(path=out/(str(name)+'.jpg'),quality=90)
def complete():
 p.wait_for_function('document.getElementById("controls").inert')
def idle(ms):
 p.wait_for_timeout(ms)
def practice(n):
 if n==12:
  for slider in ['aimSlider','speedSlider']:
   r=p.locator('#'+slider).bounding_box()
   p.touchscreen.tap(r['x']+.6*r['width'],r['y']+r['height']/2)
  for spin in ['-1','1','0']:p.tap('[data-spin="'+spin+'"]')
  shot('pitch')
  tap('pitchBtn')
  p.wait_for_selector('[data-throw="1"].guideTarget')
  shot('catch')
  p.tap('[data-throw="1"]')
  complete()
  assert 'OUT!' in p.inner_text('#instruction')
 if n==21:
  r=p.locator('#oneHandPad').bounding_box()
  x,y=r['x']+r['width']/2,r['y']+r['height']*.6
  p.mouse.move(x,y);p.mouse.down()
  p.wait_for_function("parseFloat(document.querySelector('#marker').style.left)>40")
  p.mouse.move(x,y-20);p.mouse.up()
  # The pad is already inert during the live ball. Wait for the actual
  # end-of-play prompt before using Next.
  p.wait_for_function("instruction.textContent.includes('ゴロや浮き球を試せます')",timeout=60000)
  complete()
 if n==29:
  tap('advanceBtn');complete()
  assert '二塁に到達' in p.inner_text('#instruction')
 if n==30:
  tap('returnBtn');complete()
  assert '一塁に戻り' in p.inner_text('#instruction')
 if n==31:
  complete()
  assert 'OUT!' in p.inner_text('#instruction')
  shot('miss');tap('lessonRetry')
  # Time a real tap from the on-screen throw cue. Slow rendering caps
  # game time at 32 ms per frame. Observe RAF without altering the clock.
  box=p.locator('#dodgeBtn').bounding_box()
  for delay in (240,160,310,90,390,455):
   p.wait_for_function("instruction.textContent.includes('「回避」！')")
   p.evaluate('''delay=>new Promise(resolve=>{
    let prev=performance.now();
    function wait(now){
     delay-=Math.max(0,Math.min(32,now-prev));prev=now;
     if(delay>0)requestAnimationFrame(wait);else resolve();
    }
    requestAnimationFrame(wait);
   })''',delay)
   p.touchscreen.tap(box['x']+box['width']/2,box['y']+box['height']/2)
   complete()
   print('touch after throw cue',delay,p.inner_text('#instruction'))
   if 'SAFE!' in p.inner_text('#instruction'):break
   if delay!=455:tap('lessonRetry')
  assert '二塁に到達' in p.inner_text('#instruction')
 if n in (12,21,29,30,31):shot('result'+str(n))

# Require the full ordered series on the rendered canvas, then let it wrap.
cycles={7:['STRIKE','approach','BALL','approach','BALL','approach'],
 8:['BALL','approach','STRIKE','approach'],14:['short','rolling','passed','rolling'],
 15:['HIT!','空洞へ'],18:['pillar','ceiling','wall'],23:['二塁に到達','進塁中'],
 24:['帰塁中','一塁に帰塁','進塁中'],25:['OUT!','進塁中'],26:['フライ捕球','帰塁中','OUT!','フライ'],
 27:['OUT!','進塁中'],28:['OUT!','進塁中','回避成功','SAFE!','進塁中']}
tap('titleLearn')
start=time.monotonic()
n=0
for step,size in enumerate([5,7,9,10],1):
 for i in range(1,size+1):
  n+=1
  print(n,round(time.monotonic()-start,1),p.inner_text('#lessonName'),p.inner_text('#lessonPage'))
  assert p.inner_text('#lessonPage')==f'{i} / {size}'
  assert p.get_attribute('body','data-lesson')==str(step)
  idle(560 if n not in [26,28] else 320)
  shot('%02d'%n)
  if n==6:
   for _ in range(6):
    idle(500)
    for key in ('pitch','example','bounces'):
     assert p.get_attribute('#fieldGuide','data-'+key) is None
   shot('06-static')
  for j,value in enumerate(cycles.get(n,[])):
   prop='focus' if n==18 else 'example'
   p.wait_for_selector(f'#fieldGuide[data-{prop}="{value}"]')
   shot(f'{n:02}-{j+1}')
  if n==22:idle(3400)
  practice(n)
  assert p.get_attribute('body','data-lesson')==str(step) and p.inner_text('#lessonPage')==f'{i} / {size}'
  tap('lessonAction')
p.wait_for_selector('#titleScreen')
assert not errors,errors
print('end-to-end pass',round(time.monotonic()-start,1))
p.close()
browser.close();pw.stop()
