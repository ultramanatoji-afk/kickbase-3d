"""Exercise guide layouts on phone, tablet and desktop. Use CAPTURES for evidence."""
from harness import browser, pw, page, run
import os
from pathlib import Path
out=os.getenv('CAPTURES')
if out:Path(out).mkdir(parents=True,exist_ok=True)
p=page()
p.set_default_timeout(8000)
run(p,"window.t=performance.now();performance.now=()=>window.t")
failures=[]
for w,h in [(320,568),(390,844),(568,320),(844,390),(1024,768),(1366,768)]:
 p.set_viewport_size(dict(width=w,height=h))
 p.click('#titleLearn')
 for n in range(1,32):
  errors=run(p,"""(()=>{
   const problems=[];
   const $=id=>document.getElementById(id);
   for(let i=0;i<35;i++){window.t+=1000/60;simulate(1/60,t);updatePlayCamera(1/60)}
   updateHud();
   const els=[...document.querySelectorAll('#coach button,#lessonPage,#lessonName,#instruction,#controls button,#speedSlider,#aimSlider,#oneHandPad')].filter(m=>m.offsetWidth);
   for(const e of els){
    const b=e.getBoundingClientRect();
    if(e.scrollWidth>e.clientWidth+1||e.scrollHeight>e.clientHeight+1)problems.push('overflow '+(e.id||e.textContent));
    if(b.left<-.5||b.right>innerWidth+.5||b.bottom>innerHeight+.5||b.top<-.5)problems.push('clipped '+(e.id||e.textContent));
   }
   if(stage.clientHeight<65)problems.push('stage '+stage.clientHeight);
   if(!fieldGuide.hidden){
    const inside=(x,z,y=0)=>{
      const v=new THREE.Vector3(x,y,z).project(camera);
      if(Math.max(Math.abs(v.x),Math.abs(v.y),Math.abs(v.z))>=1)problems.push('outside '+[x,z,y]);
    }
    const focus=fieldGuide.dataset.focus;
    if(focus==='zone'||focus==='shoes'){
     inside(strikeLeft-1,strikeZ);inside(strikeRight+3,strikeZ);
    }
    if(focus==='pocket'){
     const {mouth,exit,front,back}=pocketBounds;
     for(const x of [mouth,exit])for(const z of [front,back])inside(x,z,.06);
    }
    if(focus==='bounce'){
     inside(strikeCenter,strikeZ,BALL_RADIUS);inside(pitcherPos.x,pitcherPos.z,1.547);
    }
    if(focus==='base2'||focus==='base3'){
     const d=pillarDefs[focus==='base2'?4:1];
     for(const y of [0,ceilingH])for(const z of [d.z-d.d/2,d.z+d.d/2])inside(d.x-d.w/2,z,y);
    }
    if(['pocket','advance','return','force','throw','all','wait'].includes(focus))
     for(const {x,z} of basePoints.slice(1,3))inside(x,z,2.85);
    if(focus==='grass')for(const x of [grassX0,grassX1])for(const z of [grassZ0,grassZ1])inside(x,z);
    if(focus==='hr')for(const q of hrPlantBoxes){
     inside(q.min.x,q.min.z,q.min.y);inside(q.max.x,q.max.z,q.max.y);
    }
   }
   return problems;
  })()""")
  if errors:failures.append((w,h,n,errors[:4]))
  if out and n in [6,7,8,10,13,15,17,20,25,31]:
   run(p,"renderer.render(scene,camera);true")
   p.screenshot(path=Path(out)/f'{w}-{n}.jpg',quality=88)
  p.evaluate("lessonAction.click()")
 print(w,h,'31 pages',sum(f[0]==w for f in failures),'issues')
 assert p.is_visible('#titleScreen')
browser.close();pw.stop()
assert not failures,failures
