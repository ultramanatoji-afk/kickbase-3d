"""Run the three chapters against the actual controls with a reproducible game clock."""
from harness import page,run,browser,pw
p=page()
p.set_default_timeout(5000)
def click(id):
 p.locator('#'+id).click()
def play(n=1,condition='false',hz=60):
 return run(p,f"""(()=>{{
 for(let i=0;i<{n};i++){{window.t+=1000/{hz};simulate(1/{hz},t);updatePlayCamera(1/{hz});if({condition})break;}}
 updateHud();renderer.render(scene,camera);
 return document.querySelector('#instruction').textContent
 }})()""")
def check(step):
 assert p.get_attribute('body','data-lesson')==str(step)
 assert p.locator('#quiz,#answerA,#answerB').count()==0
 assert run(p,"stage.clientHeight>65&&document.querySelector('#lessonAction').getBoundingClientRect().right<=innerWidth")
def skip(n):
 for _ in range(n):click('lessonSkip')
def nextpage(n=1):
 for _ in range(n):click('lessonAction')
def done():
 return run(p,"document.getElementById('controls').inert")
run(p,"window.t=performance.now();Object.defineProperty(performance,'now',{value:()=>window.t});window.normal=[simulate,updateOpponent,detectPlayerContact,randomPlay,updatePlayCamera]")
# Check the references used by the overlays against the actual decision functions.
assert run(p,"""(()=>{
 const b=ballState;
 b.bounces=3;b.pos.set(strikeLeft,1,strikeZ);
 if(classifyPitch()[0]!=='STRIKE')return false;
 b.bounces=2;if(classifyPitch()[0]!=='BALL')return false;
 b.pos.set(strikeRight+.48,.42,strikeZ);b.bounces=5;
 if(!classifyPitch()[1].includes('Crocs'))return false;
 if(foulOutside(basePoints[1])||foulOutside(basePoints[3]))return false;
 if(!foulOutside({x:0,z:strikeZ}))return false;
 if(TWO_BH_Z!==grassZ0||!hrPlantBoxes.length||Math.max(...hrPlantBoxes.map(a=>a.max.z))!==HR_BEYOND_Z)return false;
 b.pos.set(RESULT_X0-.42,.42,TWO_BH_Z);
 if(!inResultLane())return false;
 b.pos.x=RESULT_X1+.43;
 return !inResultLane()&&basePoints[0].x===4.2&&basePoints[1].z===31.85&&MIN_HIT_Z===17.7;
})()""")
for w,h in [(667,320),(844,390)]:
 p.set_viewport_size({'width':w,'height':h})
 click('titleLearn')
 for step in range(1,4):
  check(step);assert done() and p.is_disabled('#lessonRetry')
  assert p.inner_text('#lessonAction')=='次へ'
  if step!=3:skip(1)
 click('lessonEnd')
 assert p.locator('#titleScreen').is_visible()
click('titleLearn')
captions=[]
focus='all base1 base2 base3 base0 zone shoes fair grass hr wall red wait advance return force retouch tag throw'.split()
def layout():
 return run(p,"""(()=>{
 const a=document.querySelector('#lessonAction').getBoundingClientRect(),el=document.querySelector('#instruction');
 if(el.scrollHeight>el.clientHeight+1||document.querySelector('#lessonEnd').getBoundingClientRect().right>innerWidth)throw Error('overflow')
 return [a.x,a.y,a.width,a.height,stage.offsetTop]})()""")
anchor=layout()
for i in range(19):
 check(1)
 captions.append(play(30))
 assert layout()==anchor and p.get_attribute('#fieldGuide','data-focus')==focus[i]
 assert p.inner_text('#lessonAction')=='次へ'
 if i==8:assert run(p,'hrLeaves.every(m=>m.material[2].color.getHex()===0x557b42)')
 if i==10:assert run(p,'hrLeaves.every(m=>m.material[2].color.getHex()===0x557b42)&&resultGrass.material.color.getHex()===0x66894f')
 assert done() and p.inner_text('#lessonPage')==f'{i+1} / 19'
 if i==10:
  assert '三塁柱' in p.inner_text('#instruction')
  for phase in ['pillar','ceiling','wall']*2:
   play(60)
   assert p.get_attribute('#fieldGuide','data-focus')==phase
   assert run(p,'roofGroup.visible')==(phase=='ceiling')
   assert run(p,"""pillarDefs.every(d=>{
    const m=world.children.find(o=>o.position.x===d.x&&o.position.z===d.z&&o.position.y===ceilingH/2);
    return m.material.every(mat=>(mat.color.getHex()===0x43d6ff)==="""+str(phase=='pillar').lower()+""")})""")
   assert done() and p.inner_text('#lessonPage')=='11 / 19'
 if i in [2,3,4]:
  assert run(p,"""(()=>{
   const selected="""+str({2:4,3:1,4:-1}[i])+""";
   return pillarDefs.every((d,j)=>{
    const m=world.children.find(o=>o.position.x===d.x&&o.position.z===d.z&&o.position.y===ceilingH/2);
    if(j!==selected)return m.material[1]===m.material[0];
    if(!m.material.every((mat,k)=>(mat.color.getHex()===0x51f3c0)===(k===1)))return false;
    for(const y of [0,ceilingH])for(const z of [d.z-d.d/2,d.z+d.d/2]){
     const v=new THREE.Vector3(d.x-d.w/2,y,z).project(camera);
     if(Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))>=1)return false;
    }
    return true;
   })
  })()""")
 if i==11:
  assert run(p,"""!roofGroup.visible&&camera.getWorldDirection(new THREE.Vector3()).y<-.99999&&
   [basePoints[0],KICKER,{x:-1.2,z:MIN_HIT_Z},{x:33.5,z:MIN_HIT_Z}].every(q=>{
    const v=new THREE.Vector3(q.x,0,q.z).project(camera);return Math.max(Math.abs(v.x),Math.abs(v.y))<1})""")
  for outcome in ['short','passed']:
   play(126 if outcome=='short' else 180)
   assert p.get_attribute('#fieldGuide','data-example')==outcome and not run(p,'ballState.active')
 if i in (5,6):
  play(100);assert p.get_attribute("#fieldGuide","data-example")==("STRIKE" if i==5 else "BALL") and not run(p,"ballState.active")
 if i==12:assert p.get_attribute('#fieldGuide','data-example')=='一塁で待機' and run(p,'camera.up.y===1')
 if i in [5,6,7]:
  assert run(p,"""(()=>{
   const shoes=clogs.shoes;
   if(shoes.length!==2||!shoes.every((m,j)=>m.parent===world&&m.visible&&m.position.z===strikeZ&&
     m.position.x===(j?strikeRight:strikeLeft)&&m.material.color.getHex()===("""+str(i)+"""===6?0x39edff:0xffffff)))return false;
   if("""+str(i)+"""!==5)return true;
   const zone=world.children.flatMap(g=>g.children).find(m=>m.material?.color?.getHex()===0x14ff79);
   const box=new THREE.Box3().setFromObject(zone);
   return zone.material.transparent&&zone.material.opacity<1&&Math.abs(box.min.x-strikeLeft)<1e-5&&Math.abs(box.max.x-strikeRight)<1e-5;
  })()""")
 if i>=12:
  play(218)
  assert p.get_attribute('#fieldGuide','data-example')==['一塁で待機','二塁に到達','一塁に帰塁','アウト','アウト','アウト','アウト'][i-12]
  assert run(p,'runners.length===0&&!count.outs')

 assert captions[-1].count('。')<=2
 if i==8:assert run(p,'resultGrass.material.color.getHex()===0x53daef')
 if i==9:assert run(p,"""!hrMarker.visible&&hrLeaves.length===hrPlantBoxes.length&&hrLeaves.length>0&&hrLeaves.every((m,i)=>{
 const a=new THREE.Box3().setFromObject(m),q=hrPlantBoxes[i];
 return a.min.distanceTo(q.min)<1e-5&&a.max.distanceTo(q.max)<1e-5&&m.material[2].color.getHex()===0xb9ff78})""")
 assert run(p,"!ballState.active&&!runningPlay&&document.querySelector('#fieldGuide').width>0")
 nextpage()
assert run(p,'hrMarker.visible')
assert len(set(captions))==19
for term in ['リード','盗塁','フォースアウト','タッチアウト','クロックス','ゾーン内','ファール','フライアウト','二塁打','ホームラン']:
 assert sum(term in line for line in captions)==1,term
check(2);click('lessonBack');check(1);nextpage();check(2)
assert run(p,"document.getElementById('pitchBtn').getBoundingClientRect().bottom<=innerHeight")
for target in ['aimSlider','speedSlider','pitchType']:
 assert layout()==anchor and done() and p.locator('#'+target+'.guideTarget').count()==1
 nextpage()
assert layout()==anchor and not done() and p.is_disabled('#lessonAction')
for slider in ['aimSlider','speedSlider']:
 p.locator('#'+slider).press('ArrowRight')
for spin in [0,-1,1,0]:
 p.locator('[data-spin="'+str(spin)+'"]').click()
assert p.locator('#pitchBtn.guideTarget').count()==1
click('pitchBtn')
print(play(600));assert done()
for hz in [32,60,120]:
 for manual in [True,False]:
  click('lessonRetry')
  run(p,"aimSlider.value=8;speedSlider.value=180;selectSpin(1);Math.random=()=>.99999")
  click('pitchBtn')
  play(hz*6,'!!possession',hz)
  assert run(p,"ballState.lastWasHit&&ballState.passedMinimum&&possession===fielders[0]")
  if manual:p.locator('[data-throw="1"]').click()
  result=play(hz*10,'count.outs===1',hz)
  assert done() and run(p,"count.outs===1&&ballState.reason.includes('フォース')"),(hz,manual,result)
  print('defense',hz,manual,result)
for aim,speed,spin in [(-8,70,-1),(8,70,1),(-8,180,1),(0,100,0),(8,70,-1),(-8,70,1)]:
 click('lessonRetry')
 run(p,f'aimSlider.value={aim};speedSlider.value={speed};selectSpin({spin})')
 click('pitchBtn')
 result=play(900)
 print(aim,speed,spin,result)
 assert done() and run(p,'count.outs===1&&ballState.passedMinimum')
click('lessonRetry');click('pitchBtn')
run(p,'ballState.active=false')
play(2);assert run(p,"ballState.phase==='hit'")
run(p,'ballState.active=false')
play(900)
assert done()
nextpage();check(3)
r=p.locator('#oneHandPad').bounding_box()
x=r['x']+r['width']/2;y=r['y']+r['height']*.7
assert done()
nextpage();assert p.locator('#timing.guideTarget').is_visible()
nextpage()
p.mouse.move(x+50,y);p.mouse.down();p.mouse.move(x+65,y)
assert run(p,'KICKER.x!==BATTER_CENTER')
p.mouse.up();click('lessonRetry')
for i in range(4):
 p.mouse.click(x+120,y);play(700)
 assert p.locator('#advanceBtn.guideTarget').is_enabled() and run(p,'runningPlay.batter.base===1')
 click('lessonRetry')
p.mouse.move(x,y);p.mouse.down()
play(320,"ballState.phase==='pitch'&&ballState.pos.z<=8")
p.mouse.move(x,y-9);p.mouse.up()
assert run(p,'ballState.swingAttempted')
print(play(700));assert p.locator('#advanceBtn.guideTarget').is_enabled()
click('lessonRetry');p.mouse.click(x+120,y);play(700)
check(3)
assert run(p,'runningPlay.batter.base===1')
click('advanceBtn');play(60)
assert run(p,'runningPlay.extra===1&&runnerMoving(runningPlay.batter)')
click('returnBtn');print(play(100));assert done()
assert run(p,'!runnerMoving(runningPlay.batter)&&runningPlay.batter.base===1')
nextpage()
assert p.locator('#titleScreen').is_visible()
click('titleCpu');click('lineupStart')
assert run(p,'[simulate,updateOpponent,detectPlayerContact,randomPlay,updatePlayCamera].every((f,i)=>f===normal[i])&&!online&&!runningPlay&&!hits.some(Boolean)&&!count.outs&&!match.score.some(Boolean)&&!document.body.dataset.lesson')
print('three chapters, failure recovery, repeat, skip, back, exit and CPU reset passed')
browser.close()
pw.stop()
