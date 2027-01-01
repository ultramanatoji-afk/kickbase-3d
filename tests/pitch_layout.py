"""Exercise the real rendered text runs, controls and pitch velocities."""
import subprocess, sys, os
import harness
for engine in ('webkit', 'firefox'):
    if engine in sys.argv:
        harness.browser.close()
        harness.browser = getattr(harness.pw, engine).launch(headless=not bool(os.getenv('DISPLAY')))
from harness import browser, page, pw, root, run

compare = '--compare' in sys.argv
viewports = [(568,320),(667,375),(812,375),(844,390),(932,430),(1024,768),(1180,820)]
out = root/'docs'/'quality'
samples = {}
for version in (['before','after'] if compare else ['after']):
    old = version=='before'
    source = subprocess.check_output(['git','show','v4.7.1:index.html']).decode() if old else None
    for lesson in [False,True]:
        p=page(source=source)
        p.set_viewport_size(dict(width=844,height=390))
        if lesson:
            p.click('#titleLearn')
            p.click('#lessonSkip')
            if not old:
                for _ in range(3):p.click('#lessonAction')
            p.click('#lessonAction')
            if not old: assert '100%' in p.inner_text('#instruction')
            p.click('#lessonAction')
            p.click('#lessonAction')
        else:
            p.click('#titleCpu')
            p.select_option('#firstChoice','1')
            p.click('#lineupStart')
        samples[version]=run(p,"""(()=>{
          const samples=[];
          for(const pitch of [42,49,57,66,74,83,91,98])for(const spin of [-1,0,1])
          for(let v=70;v<=180;v++){
            const b={pos:releaseOrigin(),vel:new THREE.Vector3()};
            launchPitch(b,{pitch},v,2,spin,0);
            samples.push(b.vel.toArray());
          }
          return samples
        })()""")
        for w,h in viewports:
            p.set_viewport_size(dict(width=w,height=h))
            run(p,'resize();updateHud();updatePlayCamera(1);renderer.render(scene,camera);true')
            p.click('[data-spin="-1"]')
            p.locator('#speedSlider').press('End')
            if compare and (w in (568,844,1024) and not lesson or lesson and w==844):
                p.screenshot(path=out/f'{"lesson" if lesson else "pitch"}-{w}-{version}.png')
            if old: continue
            checks=run(p,"""(()=>{
              const $=s=>document.querySelector(s), box=e=>e.getBoundingClientRect();
              const btns=[...spinButtons,$('#pitchBtn')], sliders=[aimSlider,speedSlider];
              const anchor=btns.map(e=>JSON.stringify(box(e)));
              const measured=(node)=>{
                const r=document.createRange();r.selectNodeContents(node);
                if(r.getClientRects().length!==1)throw Error('wrapping: '+node.textContent);
                return r.getBoundingClientRect();
              };
              let n=0;
              for(const spin of [-1,0,1]){
                $('[data-spin="'+spin+'"]').click();
                let prev=0;
                for(let v=70;v<=180;v++){
                  speedSlider.value=v;speedSlider.dispatchEvent(new Event('input'));
                  const s=$('#speedReadout').textContent,ratio=parseInt(s);
                  const fail=msg=>{throw Error([msg,spin,v,s,innerWidth,innerHeight,pitchHint.textContent].join(' '))};
                  if(!s.endsWith('%')||ratio<prev||ratio>100||(ratio===100)!==(v===180)||speedSlider.getAttribute('aria-valuetext')!==s)fail('percentage');
                  prev=ratio;
                  if(!pitchHint.textContent.includes('予測バウンド')||pitchHint.textContent.includes('変化量')!==!!spin)fail('preview');
                  const ranges=[$('#pitchSettings label').firstChild,$('#aimReadout'),$('#pitchSettings label:last-of-type span'),$('#speedReadout'),...pitchHint.children].filter(x=>x.textContent).map(measured);
                  const rects=[...ranges,...sliders.map(box),...btns.map(box)];
                  for(const [i,a] of rects.entries()){
                    if(!a.width||!a.height||a.top<box($('#controls')).top||a.left<0||a.right>innerWidth||a.bottom>innerHeight)fail('clipped '+i);
                    for(const b of rects.slice(i+1))
                      if(a.left<b.right&&a.right>b.left&&a.top<b.bottom&&a.bottom>b.top)fail('intersect '+i);
                  }
                  if(ranges[3].bottom>box(speedSlider).top||ranges[4].top<box(speedSlider).bottom)fail('row order');
                  if(btns.some((e,i)=>JSON.stringify(box(e))!==anchor[i]))fail('shift');
                  if($('#controls').scrollHeight>$('#controls').clientHeight)fail('vertical overflow');
                  n++;
                }
              }
              return n
            })()""")
            assert checks==333
            print('lesson' if lesson else 'game',w,h,checks)
        p.close()
if compare:
    assert samples['before']==samples['after']
    print('identical release vectors',len(samples['after']))
browser.close()
pw.stop()
