"""Run the four chapters against the actual controls with a reproducible game clock."""
from harness import page,run,browser,pw,root
html=(root/'index.html').read_text()
p=page(source=html.replace('function drawMap(){','function drawMap(){window.lessonInspect=()=>({demo,sceneRun});'))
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
run(p,"window.t=performance.now();Object.defineProperty(performance,'now',{value:()=>window.t});window.normal=[simulate,updateOpponent,detectPlayerContact,randomPlay,updatePlayCamera,removeRunner]")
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
 for step in range(1,5):
  check(step);assert done() and p.is_disabled('#lessonRetry')
  assert p.inner_text('#lessonAction')=='次へ'
  if step!=4:skip(1)
 click('lessonEnd')
 assert p.locator('#titleScreen').is_visible()
run(p,'window.roster=[teams,battingOrders,fieldOrders];true')
click('titleLearn')
captions=[]
focus=['all base1 base2 base3 base0','zone shoes bounce','fair red pocket grass hr wall','wait advance return force retouch tag throw']
sizes=[5,7,9,10]
def layout():
 return run(p,"""(()=>{
 const a=document.querySelector('#lessonAction').getBoundingClientRect(),el=document.querySelector('#instruction');
 if(el.scrollHeight>el.clientHeight+1||document.querySelector('#lessonEnd').getBoundingClientRect().right>innerWidth)throw Error('overflow')
 return [a.x,a.y,a.width,a.height,stage.offsetTop]})()""")
anchor=layout()
def number(step,n):
 check(step)
 assert p.inner_text('#lessonName').startswith(f'STEP {step}/4')
 assert p.inner_text('#lessonPage')==f'{n} / {sizes[step-1]}'
 assert layout()==anchor and p.is_enabled('#lessonAction')
 assert p.inner_text('#lessonAction')=='次へ'
def demo(kind):
 # Inspect the recorded poses, including the two frames on either side of a call.
 assert run(p,"""(()=>{
 const kind='%s',clips=window.lessonInspect().sceneRun.clips;
 if(kind==='throw'&&clips.length!==2)return false;
 const dist=(a,b)=>Math.hypot(a[0]-b[0],a[2]-b[2]);
 return clips.every(({frames},i)=>{
  const last=frames.at(-1),prev=frames.at(-2);
  const outcome={wait:'一塁で待機',advance:'二塁に到達',return:'一塁に帰塁',
     pocket:'HIT!',throw:i?'SAFE!':'OUT!'}[kind]||'OUT!';
  if(last.text!==outcome||frames.some((f,j)=>j&&dist(frames[j-1].runner,f.runner)>.24))return false;
  if(last.text==='OUT!'&&frames.slice(0,-1).some(f=>f.text==='OUT!'))return false;
  if(kind==='force'||kind==='retouch'){
   const goal=basePoints[kind==='force'?2:1];
   const atBase=f=>Math.hypot(f.guard[0]-goal.x,f.guard[2]-goal.z)<.06;
   if(!last.held||!atBase(last)||atBase(prev))return false;
   if(kind==='retouch'){
    const caught=frames.findIndex(f=>f.held);
    if(caught<=0||caught>=frames.length-1||frames[caught].text!=='フライ捕球'||last.runner[0]>=frames[caught].runner[0])return false;
   }
  }
  if(kind==='tag'&&(!last.held||dist(last.guard,last.runner)>=.72||dist(prev.guard,prev.runner)<.72))return false;
  if(kind==='pocket'){
   const enter=frames.findIndex(f=>inSecondPocket(f.ball)),award=frames.findIndex(f=>f.text==='HIT!');
   if(enter<1||award-enter<11||last.runner[0]!==basePoints[1].x)return false;
   if(frames.some((f,j)=>j>=award&&(!inSecondPocket(f.ball)||f.text!=='HIT!')))return false;
  }
  if(kind==='throw'){
   const clearance=f=>Math.hypot(f.ball.x-f.runner[0],f.ball.z-f.runner[2]);
   if(!i)return clearance(last)<=.75&&clearance(prev)>.75;
   return frames.some(f=>f.offset>1)&&frames.every(f=>clearance(f)>.75)&&last.runner[0]===basePoints[2].x;
  }
  if(kind==='return')return frames.some(f=>f.runner[0]>10)&&last.runner[0]===basePoints[1].x;
  return true;
 })
})()"""%kind),kind
def maps(step):
 for n,kind in enumerate(focus[step-1].split(),1):
  number(step,n)
  captions.append(play(30))
  assert p.get_attribute('#fieldGuide','data-focus')==kind
  assert done() and not run(p,'ballState.active||!!runningPlay||runners.length||count.outs||!!cpuSession')
  print(step,n,kind)
  if kind=='wall':
   for phase in ['pillar','ceiling','wall']*2:
    play(60)
    assert p.get_attribute('#fieldGuide','data-focus')==phase
    assert run(p,'roofGroup.visible')==(phase=='ceiling')
    assert run(p,"""pillarDefs.every(d=>{
     const m=world.children.find(o=>o.position.x===d.x&&o.position.z===d.z&&o.position.y===ceilingH/2);
     return m.material.every(mat=>(mat.color.getHex()===0x43d6ff)==="""+str(phase=='pillar').lower()+""")})""")
  if kind in ('base2','base3','base0'):
   selected={'base2':4,'base3':1,'base0':-1}[kind]
   assert run(p,"""pillarDefs.every((d,j)=>{
    const m=world.children.find(o=>o.position.x===d.x&&o.position.z===d.z&&o.position.y===ceilingH/2);
    if(j!==%d)return m.material[1]===m.material[0];
    if(!m.material.every((mat,k)=>(mat.color.getHex()===0x51f3c0)===(k===1)))return false;
    for(const y of [0,ceilingH])for(const z of [d.z-d.d/2,d.z+d.d/2]){
     const v=new THREE.Vector3(d.x-d.w/2,y,z).project(camera);
     if(Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))>=1)return false;
    }
    return true;
   })"""%selected)
  if kind=='red':
   assert run(p,"""!roofGroup.visible&&camera.getWorldDirection(new THREE.Vector3()).y<-.99999&&
    [basePoints[0],KICKER,{x:-1.2,z:MIN_HIT_Z},{x:33.5,z:MIN_HIT_Z}].every(q=>{
     const v=new THREE.Vector3(q.x,0,q.z).project(camera);return Math.max(Math.abs(v.x),Math.abs(v.y))<1})""")
   for outcome in ['short','passed']:
    play(126 if outcome=='short' else 180)
    assert p.get_attribute('#fieldGuide','data-example')==outcome
  if kind in ('zone','shoes','bounce'):
   assert run(p,"""(()=>{
    const zone=world.children.flatMap(g=>g.children).find(m=>m.material?.color?.getHex()===0x14ff79);
    const box=new THREE.Box3().setFromObject(zone);
    const demo=lessonInspect().demo;
    return clogs.shoes.length===2&&clogs.shoes.every((m,j)=>m.visible&&m.position.z===strikeZ&&
     m.position.x===(j?strikeRight:strikeLeft)&&m.material.color.getHex()===(fieldGuide.dataset.focus==='shoes'?0x39edff:0xffffff))&&
     zone.material.transparent&&zone.material.opacity<1&&Math.abs(box.min.x-strikeLeft)<1e-5&&Math.abs(box.max.x-strikeRight)<1e-5&&
     (fieldGuide.dataset.focus==='zone'
      ? !demo.prop&&!demo.cycles&&!ball.visible&&camera.getWorldDirection(new THREE.Vector3()).y<-.99999
      : demo.cycles.every(c=>{
      if(c.contact){
       const end=c.path.at(-1),a=c.path.at(-2);
       return touchesClog(a.x,a.y,a.z,end)&&!touchesClog(a.x,a.y,a.z,a.clone().lerp(end,.999));
      }
      return c.path.every(v=>!touchesClog(v.x,v.y,v.z,v)&&(c.result!=='STRIKE'||Math.abs(v.x-strikeCenter)+BALL_RADIUS<strikeWidth/2))&&
       c.path.at(-1).z===strikeZ&&c.impacts.every(k=>c.path[k].y===BALL_RADIUS);
     }));
   })()""")
   if kind=='zone':
    play(330)
    assert run(p,"!fieldGuide.dataset.example&&!fieldGuide.dataset.pitch&&!fieldGuide.dataset.bounces&&!ball.visible")
   for i,(call,count) in enumerate({'zone':[],'shoes':[('STRIKE',3),('BALL',4),('BALL',None)],'bounce':[('BALL',2),('STRIKE',3)]}[kind]):
    play((170 if not i else 252) if kind=='bounce' else (77 if not i else 150))
    assert p.get_attribute('#fieldGuide','data-example')==call
    if count:assert int(p.get_attribute('#fieldGuide','data-bounces'))==count
   if kind=='bounce':
    # Sample both sides of every impact in the second loop. The count is
    # tied to actual floor samples. No result until the plane crossing.
    assert run(p,"""(()=>{
     const {cycles,start,prop}=lessonInspect().demo;
     return cycles.every((clip,idx)=>{
      const end=clip.path.length-1,base=start+8400+idx*4200+180;
      const check=(sample,count,call='approach')=>{
       window.t=base+2850*sample/end;
       updatePlayCamera(1/60);
       return Number(fieldGuide.dataset.bounces)===count&&fieldGuide.dataset.example===call;
      };
      return clip.impacts.every((k,i)=>check(k-.25,i)&&check(k+.001,i+1)&&
       Math.abs(prop.position.y-BALL_RADIUS)<.001)&&check(end-.25,idx+2)&&
       check(end+.01,idx+2,idx?'STRIKE':'BALL')&&Math.abs(prop.position.z-strikeZ)<1e-6;
     })
    })()""")
  if kind=='fair':assert run(p,"clogs.shoes.every(m=>m.material.color.getHex()===0xffffff)")
  if kind=='pocket':
   assert run(p,"""(()=>{
    const mark=world.children.flatMap(g=>g.children).find(m=>m.material?.color?.getHex()===0x43d6ff);
    const q=new THREE.Box3().setFromObject(mark);
    return Math.abs(q.min.x-46.44)<1e-5&&Math.abs(q.max.x-47.26)<1e-5&&
      Math.abs(q.min.z-32.02)<1e-5&&Math.abs(q.max.z-43.95)<1e-5&&q.min.x>Math.max(...tilePoly.map(v=>v.x));
   })()""")
  if kind=='grass':
   assert not run(p,'world.children.flatMap(g=>g.children).some(m=>m.material?.color?.getHex()===0x43d6ff)')
   assert run(p,'resultGrass.material.color.getHex()===0x53daef')
  if kind=='hr':assert run(p,"""!hrMarker.visible&&hrLeaves.length===hrPlantBoxes.length&&hrLeaves.length>0&&hrLeaves.every((m,i)=>{
   const a=new THREE.Box3().setFromObject(m),q=hrPlantBoxes[i];
   return a.min.distanceTo(q.min)<1e-5&&a.max.distanceTo(q.max)<1e-5&&m.material[2].color.getHex()===0x43d6ff})""")
  if kind=='wall':assert run(p,'hrLeaves.every(m=>m.material[2].color.getHex()===0x557b42)&&resultGrass.material.color.getHex()===0x66894f')
  if step==4 or kind=='pocket':
   demo(kind)
   play(run(p,"Math.ceil(lessonInspect().sceneRun.period*.06)"))
  assert captions[-1].count('。')<=2
  number(step,n);nextpage()
maps(1)
click('lessonBack');check(1);nextpage()
maps(2)
assert run(p,"document.getElementById('pitchBtn').getBoundingClientRect().bottom<=innerHeight")
for i,target in enumerate(['aimSlider','speedSlider','pitchType']):
 number(2,i+4)
 assert done() and p.locator('#'+target+'.guideTarget').count()==1
 nextpage()
number(2,7)
assert not done()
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
nextpage();check(3);maps(3);number(3,7)
r=p.locator('#oneHandPad').bounding_box()
x=r['x']+r['width']/2;y=r['y']+r['height']*.7
assert done()
nextpage();number(3,8);assert p.locator('#timing.guideTarget').is_visible()
nextpage()
p.mouse.move(x+50,y);p.mouse.down();p.mouse.move(x+65,y)
assert run(p,'KICKER.x!==BATTER_CENTER')
p.mouse.up();click('lessonRetry')
for i in range(4):
 p.mouse.click(x+120,y);play(1000)
 assert done() and p.get_attribute('body','data-lesson')=='3'
 click('lessonRetry')
for lift in (0,26):
 p.mouse.move(x,y);p.mouse.down()
 play(320,"ballState.phase==='pitch'&&ballState.pos.z<=8")
 p.mouse.move(x,y-lift);p.mouse.up()
 assert run(p,'ballState.swingAttempted')
 print(play(1000));assert done()
 click('lessonRetry')
nextpage();check(4);click('lessonBack');number(3,9);nextpage()
maps(4)
assert len(set(captions))==len(captions)==21
number(4,8)
assert run(p,'runningPlay.batter.base===1&&!runnerMoving(runningPlay.batter)')
click('advanceBtn');play(420)
assert done() and run(p,'runningPlay.batter.base===2')
click('lessonRetry');click('advanceBtn');play(45);nextpage()
number(4,9);play(60);click('returnBtn');play(12)
assert run(p,'runningPlay.batter.target===1')
click('advanceBtn');play(18);assert run(p,'runningPlay.batter.target===2')
click('returnBtn');play(180)
assert done() and run(p,'!runnerMoving(runningPlay.batter)&&runningPlay.batter.base===1')
nextpage();number(4,10);play(420);assert done() and run(p,'count.outs===1')
click('lessonRetry');play(200,"relay?.stage==='runner'");nextpage()
assert p.locator('#titleScreen').is_visible()
assert run(p,"[teams,battingOrders,fieldOrders].every((x,i)=>x===roster[i])&&fielders.every(f=>f.model.visible)&&!cpuSession&&!relay&&hrMarker.visible&&!document.body.hasAttribute('data-guide')")
# Exercise the render path: removed Three.js meshes can stay on the GPU
# even though they have vanished from the scene and the runner list.
allocations=[]
for _ in range(4):
 click('titleLearn');skip(3)
 for i in range(10):
  if i:nextpage()
  play(30)
 click('lessonRetry');play(30);click('lessonEnd')
 allocations.append(run(p,"[world.children.length,renderer.info.memory.geometries,renderer.info.memory.textures,renderer.info.programs.length]"))
print('post-exit resources',allocations)
assert all(a==allocations[0] for a in allocations),allocations
click('titleCpu');click('lineupStart')
assert run(p,'[simulate,updateOpponent,detectPlayerContact,randomPlay,updatePlayCamera,removeRunner].every((f,i)=>f===normal[i])&&!online&&!runningPlay&&!hits.some(Boolean)&&!count.outs&&!match.score.some(Boolean)&&!document.body.dataset.lesson')
print('31 pages, all clips, real controls, retry, skip, back, exit and CPU reset passed')
browser.close()
pw.stop()
