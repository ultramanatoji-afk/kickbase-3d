"""Exercise lesson controls on the real game with a reproducible simulation clock."""
from harness import page,run,browser,pw
p=page()
p.set_default_timeout(5000)
p.set_viewport_size({'width':844,'height':390})
def click(id):
 p.locator('#'+id).click()
def play(n=1,condition='false'):
 return run(p,f"""(()=>{{
 for(let i=0;i<{n};i++){{window.t+=1000/60;simulate(1/60,t);updatePlayCamera(1/60);if({condition})break;}}
 updateHud();renderer.render(scene,camera);
 return document.querySelector('#instruction').textContent
 }})()""")
def action(label):
 assert p.locator('#lessonAction').is_visible() and label==p.locator('#lessonAction').inner_text(),p.locator('#instruction').inner_text()
 click('lessonAction')
def kick():
 r=p.locator('#oneHandPad').bounding_box()
 x=r['x']+r['width']/2;y=r['y']+r['height']*.7
 p.mouse.move(x-20,y);p.mouse.down();p.mouse.move(x,y)
 play(320,"ballState.phase==='pitch'&&ballState.pos.z<=8")
 pos=run(p,'ballState.pos.x')
 p.mouse.move(x-(pos-16.12)/5*r['width']*.42,y-9);p.mouse.up()
 return play(420)
run(p,"window.t=performance.now();Object.defineProperty(performance,'now',{value:()=>window.t});window.normal=[simulate,updateOpponent]")
for w,h in [(667,320),(844,390)]:
 p.set_viewport_size({'width':w,'height':h})
 click('titleLearn')
 assert run(p,"stage.clientHeight>65&&document.getElementById('pitchBtn').getBoundingClientRect().bottom<=innerHeight")
 click('lessonSkip');click('lessonRetry');click('lessonEnd')
 assert p.locator('#titleScreen').is_visible()
click('titleLearn')
click('pitchBtn')
assert not run(p,'ballState.active')
for slider in ['aimSlider','speedSlider']:
 p.locator('#'+slider).press('ArrowRight')
for spin in [0,-1,1,0]:
 p.locator('[data-spin="'+str(spin)+'"]').click()
click('pitchBtn')
print(play(400))
action('次へ')
# Release before the windup finishes, then retry using a timed pointer gesture.
p.mouse.move(360,320);p.mouse.down();p.mouse.move(410,320);p.mouse.up()
print(play(400))
action('再挑戦')
def batting():
 for i in range(12):
  result=kick()
  if 'キック成功' in result or '赤線を通過' in result:return result
  action('再挑戦')
 raise AssertionError('batting '+result)
print(batting());action('走塁へ')
click('advanceBtn');play(40)
assert run(p,'runningPlay.extra===1&&runnerMoving(runningPlay.batter)')
click('returnBtn');print(play(60));action('次へ')
click('answerB')
assert 'もう一度' in p.locator('#instruction').inner_text()
for i in 'ABABABA':click('answer'+i);click('lessonAction')
for i in range(12):
 click('pitchBtn');result=play(500)
 if '捕球！' in result:break
 action('再挑戦')
assert '捕球！' in result
p.locator('[data-throw="1"]').click();print(play(200))
action('攻撃へ')
print(batting());click('advanceBtn');print(play(1200));action('タイトルへ')
click('titleCpu');click('lineupStart')
assert run(p,'simulate===normal[0]&&updateOpponent===normal[1]&&!online&&!runningPlay&&!hits.some(Boolean)&&!count.outs&&!match.score.some(Boolean)&&!document.body.dataset.lesson')
print('5 lessons, retries, repeat, skip, home, CPU reset passed')
browser.close()
pw.stop()
