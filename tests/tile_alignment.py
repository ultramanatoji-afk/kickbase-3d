"""Check rendered shoes against actual texture seams. Run from a checkout with 264df8e."""
from harness import browser, page, run, root, pw
import subprocess, sys

out = root / 'docs/zone'
for previous in ([False] if '--current-only' in sys.argv else [True, False]):
    key = 'before' if previous else 'after'
    source = subprocess.check_output(['git','show','264df8e:index.html']).decode() if previous else None
    p = page(source=source)
    p.set_viewport_size(dict(width=1400,height=700))
    p.click('#titleCpu')
    p.click('#lineupStart')
    # Use an orthographic camera with a fixed world-space frame in BOTH versions.
    # Never move the floor, the strike area, or either shoe for the measurement.
    p.add_style_tag(content="""
        #stage {position:fixed!important;inset:0!important;width:1400px!important;
                height:300px!important;z-index:10000}
        #stage>*:not(#view):not(.measure){visibility:hidden!important}
        .measure{position:absolute;transform:translate(-50%,-50%);color:white;top:250px;
                 font:700 36px/1 system-ui;text-shadow:0 1px 5px #4b230d;}
    """)
    positions = run(p,"""(()=>{
      resize();roofGroup.visible=false;
      const view=new THREE.OrthographicCamera(-7,7,1.5,-1.5,.1,100);
      view.position.set(16,8,5.5);
      view.up.set(0,0,-1);view.lookAt(16,0,5.5);
      renderer.render(scene,view);
      const box=clogs.shoes.map(m=>new THREE.Box3().setFromObject(m));
      const px=v=>(v.clone().project(view).x+1)*stage.clientWidth/2;
      const seamX=[];
      floor.material.map.updateMatrix();
      for(let k=0;k<=10;k++){
        const from=new THREE.Vector3(11+k,1,5.56);
        const hit=new THREE.Raycaster(from,new THREE.Vector3(0,-1,0)).intersectObject(floor,false)[0];
        const u=hit.uv.applyMatrix3(floor.material.map.matrix).x;
        if(Math.abs(u-Math.round(u))>1e-8)throw Error('floor seam '+k);
        seamX.push(px(hit.point));
      }
      window.gridPx=seamX;
      return [px(box[0].max)-seamX[0],px(box[1].min)-seamX[10]];
    })()""")
    print(key, 'left/right offset at 100px per tile',positions)
    assert all(abs(delta-(12 if previous else 0))<1e-6 for delta in positions)
    stage = p.locator('#stage')
    stage.screenshot(path=out/('grid-'+key+'.png'))
    if not previous:
        # A second screenshot with only numbers in the adjacent floor row.
        # The seams and the entire row containing the models stay untouched.
        run(p,"""for(let i=0;i<10;i++){
           const el=document.createElement('span');el.className='measure';
           el.textContent=i+1;
           el.style.left=(gridPx[i]+gridPx[i+1])/2+'px';
           stage.append(el);
        }""")
        stage.screenshot(path=out/'grid-count.png')
    p.close()

# Same camera and green band as the normal touch tutorial. Check both raised
# soles on screen as well as the projection reset when leaving the zone lesson.
p=page()
p.set_viewport_size(dict(width=844,height=390))
run(p,'window.t=performance.now();Object.defineProperty(performance,"now",{value:()=>window.t})')
p.click('#titleLearn')
for i in range(9):
    if i:p.click('#lessonAction')
    run(p,'for(let i=0;i<30;i++){window.t+=1000/60;simulate(1/60,t);updatePlayCamera(1/60)}')
    if i in (5,6):
        offsets=run(p,"""(()=>{
          renderer.render(scene,camera);
          const result=[];
          for(const [j,shoe] of clogs.shoes.entries()){
            const v=shoe.geometry.attributes.position;
            const side=j?21:11;
            const floorX=new THREE.Vector3(side,0,strikeZ).project(camera).x;
            let d=Infinity;
            for(let k=0;k<v.count;k++){
              const q=new THREE.Vector3().fromBufferAttribute(v,k).applyMatrix4(shoe.matrixWorld);
              d=Math.min(d,Math.abs(q.project(camera).x-floorX));
            }
            result.push(d*stage.clientWidth/2);
          }
          return result;
        })()""")
        print('tutorial', i+1, 'gap px', offsets)
        assert max(offsets)<1e-5
        p.screenshot(path=out/('grid-lesson-'+str(i+1)+'.png'))
    if i==7:
        assert run(p,"camera.projectionMatrix.elements[15]===1")
    if i==8:
        assert run(p,'camera.projectionMatrix.elements[15]===0')
p.close()
browser.close()
pw.stop()
