"""Render the production scene and lesson via the real controls, with no asset substitutions."""
from harness import browser, page, pw, run, root
import subprocess
out=root/'docs'/'zone'
out.mkdir(exist_ok=True)
for version in ['before','after']:
 source=subprocess.check_output(['git','show','d060809:index.html']).decode() if version=='before' else None
 def frame(view,code='',stage=False):
  run(p,code+';renderer.render(scene,camera);true')
  target=p.locator('#stage') if stage else p
  target.screenshot(path=out/(view+'-'+version+'.jpg'),quality=94)
 for side in ['0','1']:
  p=page(source=source)
  p.set_viewport_size(dict(width=1000,height=500))
  p.click('#titleCpu');p.select_option('#firstChoice',side);p.click('#lineupStart')
  role='pitcher' if side=='1' else 'kicker'
  frame(role,"resize();updateHud();setView('"+role+"')")
  print(version,role,run(p,'[renderer.info.render.calls,renderer.info.render.triangles]'))
  if side=='0':
   # Inspect geometry from a neutral inspection camera without game HUD overlap.
   p.add_style_tag(content='#stage>*:not(canvas){visibility:hidden!important}')
   frame('top',"""roofGroup.visible=false;camera.fov=46;camera.updateProjectionMatrix();camera.up.set(0,0,-1);
   camera.position.set(strikeCenter,15/camera.aspect/.84,strikeZ);camera.lookAt(strikeCenter,0,strikeZ)""",True)
   frame('front',"""camera.up.set(0,1,0);camera.position.set(strikeCenter,2,strikeZ+15/camera.aspect/.84);camera.lookAt(strikeCenter,.2,strikeZ)""",True)
   frame('model',"""camera.position.set(strikeRight+1.05,1.58,strikeZ-1.6);camera.lookAt(strikeRight+.34,.20,strikeZ-.28)""",True)
   if not source:print(run(p,'[clogs.bounds,clogs.shoes.map(m=>new THREE.Box3().setFromObject(m)),clogs.faces.length]'))
  p.close()
 p=page(source=source)
 p.set_viewport_size(dict(width=844,height=390))
 run(p,'window.t=performance.now();Object.defineProperty(performance,"now",{value:()=>window.t})')
 p.click('#titleLearn')
 for i in range(7):
  if i:p.click('#lessonAction')
  run(p,'for(let i=0;i<30;i++){window.t+=1000/60;simulate(1/60,t);updatePlayCamera(1/60)}')
  if i>=5:
   if not source and i==6:run(p,'window.t+=5000;updatePlayCamera(1/60)')
   frame(['zone','contact'][i-5],"window.t+=1400;updatePlayCamera(1/60)")
 p.close()
browser.close()
pw.stop()
