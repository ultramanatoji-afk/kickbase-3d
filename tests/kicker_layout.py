"""Measure HUD occlusion in the actual kicker camera. Use --compare for PNG evidence."""
import os
import subprocess
import sys
import harness

engine = next((e for e in ('webkit','firefox') if e in sys.argv), 'chromium')
if engine != 'chromium':
    harness.browser.close()
    harness.browser = getattr(harness.pw, engine).launch(headless=not bool(os.getenv('DISPLAY')))
from harness import browser, page, pw, root, run

phones = [(320,568),(375,667),(375,812),(390,844),(393,852),(402,874),
          (414,736),(414,896),(428,926),(430,932),(440,956)]
tablets = [(744,1133),(768,1024),(810,1080),(820,1180),(834,1194),(1024,1366)]
sizes = [size for w,h in phones+tablets for size in [(w,h),(h,w)]]
# Smaller usable viewports with Safari chrome, plus narrow split screens.
sizes += [(320,520),(375,550),(390,635),(430,720),(480,700),(540,750)]
compare = '--compare' in sys.argv
out = root/'docs'/'quality'/'kicker'
if compare:
    out.mkdir(exist_ok=True)
measure = """(()=>{
  const $=id=>document.getElementById(id), rect=id=>$(id).getBoundingClientRect();
  resize();updatePlayCamera(1);updateHud();renderer.render(scene,camera);
  const s=rect('stage'),hud=rect('gameHud'),pad=rect('oneHandPad'),gauge=rect('timing');
  if(currentView!=='kicker'||camera.fov!==66||!pad.width||!gauge.width||!s.height)
    throw Error('missing kicker view');
  const points=[];
  function screen(point){
    const p=point.clone().project(camera);
    points.push([s.left+(1+p.x)*s.width/2,s.top+(1-p.y)*s.height/2]);
  }
  // Include all eight corners of both rendered shoe boxes and all four
  // corners of the same floor strip used by the strike-zone demonstration.
  for(const shoe of clogs.shoes){
    const {min,max}=new THREE.Box3().setFromObject(shoe);
    for(const x of [min.x,max.x])for(const y of [min.y,max.y])for(const z of [min.z,max.z])
      screen(new THREE.Vector3(x,y,z));
  }
  const back=Math.floor(strikeZ/TILE)*TILE;
  for(const x of [strikeLeft,strikeRight])for(const z of [back,back+TILE])
    screen(new THREE.Vector3(x,.07,z));
  const x=points.map(p=>p[0]),y=points.map(p=>p[1]);
  const band={left:Math.min(...x),top:Math.min(...y),right:Math.max(...x),bottom:Math.max(...y)};
  const gap=(a,b)=>Math.max(a.left-b.right,b.left-a.right,a.top-b.bottom,b.top-a.bottom);
  const inset=(a,b)=>Math.min(b.left-a.left,a.right-b.right,b.top-a.top,a.bottom-b.bottom);
  const err=[];
  if(inset(s,band)<2)err.push('clipped shoes');
  const overlays=[hud,gauge,pad];
  for(const [i,a] of overlays.entries()){
    if(!a.width||!a.height||a.left<0||a.top<0||a.right>innerWidth||a.bottom>innerHeight)
      err.push('clipped UI '+i);
    if(gap(band,a)<3)err.push('zone overlap '+i);
    for(const b of overlays.slice(i+1))if(gap(a,b)<3)err.push('controls overlap '+i);
  }
  if(gap(hud,rect('marker'))<3||gap(band,rect('marker'))<3)err.push('marker');
  if(gap(hud,rect(document.body.dataset.lesson?'coach':'scoreboard'))<0)err.push('header');
  if(hud.width>116||hud.height>70)err.push('oversized HUD');
  if(parseFloat(getComputedStyle($('call')).fontSize)<13||
     parseFloat(getComputedStyle(document.querySelector('.countRow b')).fontSize)<12)err.push('text');
  const items=[...document.querySelectorAll('#gameHud b,#countBoard i')];
  if(items.length!==13)err.push('missing lamps');
  const boxes=items.map(n=>n.getBoundingClientRect());
  for(const [i,a] of boxes.entries()){
    if(a.width<9||!a.height||inset(hud,a)<0||gap(a,rect('call'))<0)err.push('lamp '+i);
    if(boxes.slice(i+1).some(b=>gap(a,b)<0))err.push('lamp overlap '+i);
  }
  const call=$('call'),saved=call.textContent;
  for(const label of ['READY','PITCHING','HIT!','2BASE HIT!','HOME RUN!','ERROR!','OUT!','STRIKE','BALL','WALK','SAFE!','FOUL!']){
    call.textContent=label;
    const range=document.createRange();range.selectNodeContents(call);
    if(range.getClientRects().length!==1||inset(hud,range.getBoundingClientRect())<0||
        gap(range.getBoundingClientRect(),rect('countBoard'))<0||rect('gameHud').width!==hud.width)
        err.push('call '+label);
  }
  call.textContent=saved;
  return {err,clearance:gap(band,hud),edge:inset(s,band),width:hud.width,height:hud.height};
})()"""

def open_kicker(mode,source):
    p=page(source=source)
    p.set_viewport_size(dict(width=844,height=390))
    if mode=='lesson':
        p.click('#titleLearn')
        p.click('#lessonSkip')
        p.click('#lessonSkip')
        for _ in range(6):p.click('#lessonAction')
        p.click('#lessonAction')  # cue on the timing meter
    elif mode=='cpu':
        p.click('#titleCpu')
        p.select_option('#firstChoice','0')
        p.click('#lineupStart')
    else:
        # Only layout is under test here. Room setup is covered by tests/rooms.py.
        run(p,"document.getElementById('titleScreen').hidden=true;netMode='"+mode+
            "';localSide=0;netSession={room:'sim',subscriptions:[]};openLineup();beginOnline();showConnection('接続済み');true")
    return p

failed=[]
for mode in ('cpu','lesson','host','guest'):
    for old in ([True,False] if compare and mode=='cpu' else [False]):
        source=subprocess.check_output(['git','show','v4.7.2:index.html']).decode() if old else None
        p=open_kicker(mode,source)
        checks=[]
        for w,h in sizes:
            p.set_viewport_size(dict(width=w,height=h))
            info=run(p,measure)
            checks.append(info)
            if info['err'] and not old:
                failed.append((mode,w,h,info))
            if compare and (mode=='cpu' and (w,h) in [(320,568),(375,667),(390,844),(844,390),(430,932),(932,430),(768,1024),(1024,768),(820,1180),(1180,820)] or
                            mode=='lesson' and (w,h) in [(375,667),(390,844),(844,390),(1024,768)]):
                p.screenshot(path=out/f'{mode}-{w}x{h}-{"before" if old else "after"}.png')
        print(engine,mode,'baseline' if old else 'candidate',len(checks),'views,',
              sum('zone overlap 0' in c['err'] for c in checks),'occluded,',
              sum('clipped shoes' in c['err'] for c in checks),'clipped, min HUD gap and edge px',
              *(round(min(c[key] for c in checks),1) for key in ['clearance','edge']),flush=True)
        p.close()
browser.close()
pw.stop()
assert not failed, (len(failed),failed[:4])
