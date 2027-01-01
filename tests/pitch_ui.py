"""Actual controls, no network or game-state changes during a preview."""
from harness import page,run,browser,pw,root
import subprocess,sys
compare='--compare' in sys.argv
def frame():
 run(p,"resize();updateHud();updatePlayCamera(1);renderer.render(scene,camera);true")
def photo(key):
 if compare:
  frame()
  out=root/'docs'/'pitch'
  out.mkdir(exist_ok=True)
  p.screenshot(path=out/(key+'-'+version+'.jpg'),quality=86)
def click(el):
 p.locator(el).click(timeout=4500)
for version in (['before','after'] if compare else ['after']):
 source=subprocess.check_output(['git','show','3bfa58c:index.html']).decode() if version=='before' else None
 p=page(source=source)
 p.set_viewport_size(dict(width=844,height=390))
 click('#titleCpu');p.select_option('#firstChoice','1');click('#lineupStart')
 frame()
 click('[data-spin="-1"]')
 p.locator('#speedSlider').press('Home')
 photo('pitch')
 print(version,run(p,"""(()=>{
 const times=[];
 for(let i=0;i<121;i++){
  const t=performance.now();speedSlider.value=70+(i%111);
  speedSlider.dispatchEvent(new Event('input'));times.push(performance.now()-t);
 }
 return [times.sort((a,b)=>a-b)[60],times[114],times[120]]
})()"""))
 if not source:
  assert run(p,"""(()=>{
   const f=previewPitch;let calls=0;
   previewPitch=(...args)=>{calls++;return f(...args)};
   const saved=window.seed;
   for(let i=0;i<120;i++)updateHud();
   if(calls)return false;
   aimSlider.value=-5;aimSlider.dispatchEvent(new Event('input'));
   previewPitch=f;return calls===1&&window.seed===saved;
  })()""")
  for w,h in [(844,390),(667,320),(568,320)]:
   p.set_viewport_size(dict(width=w,height=h))
   frame()
   label=p.locator('#pitchForecast')
   assert label.is_visible()
   box=p.locator('#pitchBtn').bounding_box()
   for spin in [0,1,-1]:
    click('[data-spin="'+str(spin)+'"]')
    texts=[]
    for key in ['Home','End']:
     p.locator('#speedSlider').press(key)
     texts.append(label.inner_text())
     assert ('変化量' in texts[-1])==bool(spin)
     assert box==p.locator('#pitchBtn').bounding_box()
     assert run(p,"""(()=>{
      const rect=pitchHint.getBoundingClientRect();
      return pitchHint.scrollWidth<=pitchHint.clientWidth+1&&rect.right<=innerWidth&&
       rect.top>=speedSlider.getBoundingClientRect().bottom&&rect.bottom<=document.getElementById("pitchType").getBoundingClientRect().top
     })()"""),(w,texts,label.bounding_box(),run(p,"[pitchHint.scrollWidth,pitchHint.clientWidth,speedSlider.getBoundingClientRect().top]"))
    assert texts[0]!=texts[1] and p.inner_text('#speedReadout')=='100%'
  click('#pitchBtn')
  assert run(p,"ballState.phase==='windup'")
 p.close()
 p=page(source=source)
 p.set_viewport_size(dict(width=844,height=390))
 click('#titleLearn');click('#lessonSkip');click('#lessonAction')
 if not source:
  for _ in range(3):click('#lessonAction')
 photo('lesson')
 if not source:
  click('#lessonSkip')
  assert not p.locator('#pitchForecast').is_visible()
  click('#lessonEnd');click('#titleCpu');click('#lineupStart')
  assert not p.locator('#pitchForecast').is_visible()
 p.close()
browser.close();pw.stop()
