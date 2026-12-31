"""Isolate draw costs for the two actual clogs. Alternate runs with a GPU readback per batch."""
from harness import browser, page, run, pw
import json, statistics, subprocess, sys
base=sys.argv[1] if len(sys.argv)>1 else 'd060809'
samples={base:[], 'current':[]}
for ref in (base,'current','current',base):
 p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
 result=run(p,"""(()=>{
  document.getElementById('titleScreen').hidden=true;
  openLineup();choosingLineup=false;resize();setView('kicker');
  const pair=typeof clogs==='undefined'
   ?world.children.filter(m=>m.isGroup&&m.position.z===strikeZ&&
     [strikeLeft-.48,strikeRight+.48].includes(m.position.x))
   :clogs.shoes;
  if(pair.length!==2)throw Error('missing shoes');
  const layer=new THREE.Scene();
  layer.add(...pair);
  const gl=renderer.getContext(),pixel=new Uint8Array(4);
  const rows=[];
  const measure=visible=>{
    layer.visible=visible;
    const start=performance.now();
    for(let i=0;i<60;i++)renderer.render(layer,camera);
    gl.readPixels(0,0,1,1,gl.RGBA,gl.UNSIGNED_BYTE,pixel);
    return [(performance.now()-start)/60,renderer.info.render.calls,renderer.info.render.triangles];
  };
  measure(true);measure(false);
  for(let i=0;i<8;i++){
   const first=measure(i%2===0),second=measure(i%2!==0);
   const [[full,calls,tris],[empty]]=i%2===0?[first,second]:[second,first];
   if(!calls||!tris)throw Error('frustum');
   rows.push({full,empty,calls,tris});
  }
  return rows;
 })()""")
 samples[ref]+=result
 p.close()
browser.close()
pw.stop()
for name,rows in samples.items():
 print(name,rows[0]['calls'],rows[0]['tris'],statistics.median(r['full'] for r in rows),
       statistics.median(r['empty'] for r in rows),flush=True)
print(json.dumps(samples))
