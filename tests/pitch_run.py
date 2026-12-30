"""Follow the tutorial with real clicks and a controlled animation clock."""
from harness import page,run,browser,pw,root
import sys
p=page()
p.set_viewport_size(dict(width=844,height=390))
p.set_default_timeout(5000)
def click(sel):
 p.locator('#'+sel).click()
def play(n,until='false'):
 return run(p,"""(()=>{
  for(let i=0;i<%d;i++){t+=1000/60;simulate(1/60,t);updatePlayCamera(1/60);if(%s)break}
  updateHud();renderer.render(scene,camera);
  return [document.querySelector('#instruction').innerText,relay?.stage,relay?.duration,relay?.t,count.outs,runners[0]?.base]
 })()"""%(n,until))
def photo(name):
 if '--compare' in sys.argv:
  p.screenshot(path=root/'docs'/'pitch'/('run-'+name+'.jpg'),quality=85)
run(p,"window.t=performance.now();performance.now=()=>window.t")
click('titleLearn')
for i in range(18):click('lessonAction')
play(30);play(218)
assert p.get_attribute('#fieldGuide','data-example')=='アウト'
play(312)
assert p.get_attribute('#fieldGuide','data-example')=='回避成功'
photo('guide')
click('lessonSkip');click('lessonSkip');click('lessonAction');click('lessonAction')
for trial in ('late','early','dodge','turn'):
 if trial!='late':click('lessonRetry')
 p.locator('#oneHandPad').click(position={'x':12,'y':12})
 play(700)
 click('advanceBtn')
 play(15)
 if trial=='turn':
  click('returnBtn');play(6)
  assert run(p,'runners[0].target===1')
  click('advanceBtn');play(1)
  assert run(p,'runners[0].target===2')
 if trial=='early':click('dodgeBtn')
 info=play(180,"relay?.stage==='runner'&&relay.duration-relay.t<=.25")
 print(trial,info)
 assert info[1]=='runner'
 if trial=='dodge':
  click('dodgeBtn');play(12)
  assert run(p,"runners[0].evade.offset>.85")
  photo('practice')
 if trial=='turn':
  click('returnBtn');play(2)
  assert run(p,'runners[0].target===1')
 info=play(800)
 print(trial,info)
 assert p.is_enabled('#lessonAction')
 if trial=='dodge':assert info[4:]==[0,2] and 'SAFE!' in info[0]
 elif trial=='turn':assert info[4:]==[0,1]
 else:assert info[4]==1 and 'OUT!' in info[0]
click('lessonAction')
assert p.is_visible('#titleScreen')
browser.close();pw.stop()
