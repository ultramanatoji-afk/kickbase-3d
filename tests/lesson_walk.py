from harness import browser,url,pw
import sys
p=browser.new_page(viewport={'width':844,'height':390},has_touch=True)
p.set_default_timeout(25000)
p.on('pageerror',lambda e:print('JS error',e.message[:100]))
p.goto(sys.argv[1] if len(sys.argv)>1 else url)
def tap(id):
 p.tap('#'+id)
def shot(id):
 p.wait_for_timeout(500)
 p.screenshot(path='/tmp/guide-review-'+str(id)+'.png')
 print(id,p.inner_text('#lessonName'),p.inner_text('#instruction')[:25])
tap('titleLearn')
for i in range(19):
 if i>=12:
  p.wait_for_selector('#fieldGuide[data-example]')
  if i>12:p.wait_for_timeout(1180)
 shot(i)
 if i>12:
  expected='アウト' if i>=15 else '二塁に到達' if i==13 else '一塁に帰塁'
  p.wait_for_selector(f'#fieldGuide[data-example="{expected}"]')
  shot('end'+str(i))
 if i==10:
  for n in ['pillar','ceiling']:
   p.wait_for_selector(f'#fieldGuide[data-focus="{n}"]');shot(n)
 if i==1:tap('lessonBack');tap('lessonAction')
 tap('lessonAction')
shot(19)
for _ in range(3):tap('lessonAction')
for slider in ['aimSlider','speedSlider']:
 r=p.locator('#'+slider).bounding_box()
 p.touchscreen.tap(r['x']+.6*r['width'],r['y']+r['height']/2)
for spin in ['0','-1','1']:p.tap('[data-spin="'+spin+'"]')
shot('pitch')
tap('pitchBtn')
p.wait_for_selector('[data-throw="1"].guideTarget',timeout=55000)
p.tap('[data-throw="1"]')
p.wait_for_function("document.getElementById('controls').inert")
shot(26)
assert 'アウト！' in p.inner_text('#instruction')
tap('lessonAction')
shot(20);tap('lessonAction');shot(21);tap('lessonAction')
r=p.locator('#oneHandPad').bounding_box()
p.mouse.move(r['x']+r['width']/2,r['y']+40);p.mouse.down()
p.wait_for_function("parseFloat(document.querySelector('#marker').style.left)>45",timeout=20000)
p.mouse.up()
p.wait_for_selector('#advanceBtn.guideTarget',timeout=55000)
shot('kick')
tap('advanceBtn');p.wait_for_timeout(1000);tap('returnBtn')
p.wait_for_function("document.getElementById('controls').inert")
shot(23)
tap('lessonAction');p.wait_for_selector('#titleScreen')
print('end-to-end pass')
browser.close();pw.stop()
