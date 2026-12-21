"""Compare actual HUD writes and steady-scene rendering. Run with --compare locally."""
from harness import page, run, browser, pw
import sys,subprocess,statistics,math
compare='--compare' in sys.argv
versions=['v4.0.0','08d4625','current'] if compare else ['current']
for lap in range(len(versions)):
 for version in versions[lap:]+versions[:lap]:
  source=None if version=='current' else subprocess.check_output(['git','show',version+':index.html']).decode()
  p=page(source=source)
  info=run(p,"""(()=>{
    document.getElementById('titleCpu').click();document.getElementById('lineupStart').click();
    updateHud();
    const obs=new MutationObserver(()=>{});
    obs.observe(document.body,{subtree:true,childList:true,attributes:true,characterData:true});
    function measure(){
      const records=obs.takeRecords();
      return [records.length,records.filter(e=>e.target.closest?.('#scoreTable,#batterLine,#matchInfo')).length]
    }
    const t=performance.now();
    for(let i=0;i<600;i++)updateFrameHud(10000+i*1000/60);
    const cost=performance.now()-t,idle=measure();
    nextBatter('K');updateHud();
    const changes=obs.takeRecords();
    const table=changes.filter(e=>e.target.id==='scoreTable').length;
    obs.disconnect();
    return {idle,cost,table,info:document.getElementById('matchInfo').textContent};
  })()""")
  print(version,info,flush=True)
  assert '2番' in info['info'] and info['idle'][1]==0
  if version=='current':assert info['idle'][0]==0 and not info['table']
  if compare:
   for fixed in ([False,True] if lap!=1 else [True,False]):
    p.evaluate("fixed=>document.querySelector('#stage').style.flex=fixed?'0 0 180px':''",fixed)
    w,h,frames=run(p,"""(async()=>{
      resize();let last=0;const times=[];
      for(let i=0;i<54;i++){
       const now=await new Promise(requestAnimationFrame);
       if(i>=9)times.push(now-last);
       last=now;updateFrameHud(now);renderer.render(scene,camera);
      }
      return [canvas.width,canvas.height,times];
    })()""")
    print(version,w,h,'fps',round(1000/statistics.mean(frames),2),'p95',round(sorted(frames)[math.ceil(.95*len(frames))-1],1),flush=True)
  p.close()
browser.close()
pw.stop()
