"""Check every shared player rig, plus the actual v4.7.3 kick contact path."""
import subprocess
from harness import browser, page, pw, run

original = subprocess.check_output(['git', 'show', 'v4.7.3:index.html']).decode()

def check(source):
    p = page(source=source)
    p.click('#titleCpu')
    p.select_option('#firstChoice', '0')
    p.click('#lineupStart')
    result = run(p, """(()=>{
        const runner=spawnRunner(12,11,1).model;
        prepareRunners();
        const players=[kicker,...fielders.map(f=>f.model),runner,...spareRunners,
                       makePlayer3D('runner'),makePlayer3D('fielder')];
        const feet=[];
        for(const player of players){
            const {lLeg,rLeg}=player.userData.rig;
            for(const leg of [lLeg,rLeg]){
                const foot=leg.knee.getObjectByName('bareFoot');
                feet.push(!!foot && foot.isMesh && foot.visible &&
                    foot.material.color.equals(leg.shin.material.color) &&
                    foot.children.filter(c=>c.isMesh && c.visible).length===5 &&
                    !leg.shoeG.children.length);
            }
        }
        swingActive=true;
        swingStart=0;
        const samples=[];
        for(let t=0;t<=600;t+=5){
            updateKickerAnim(t);
            sampleKickerMotion(t);
            const {lLeg,rLeg}=kicker.userData.rig;
            samples.push([pose(kicker),...[lLeg,rLeg].map(leg=>
                leg.shoeG.getWorldPosition(new THREE.Vector3()).toArray()),
                kickerMotion.rightFootVel.toArray()]);
        }
        return {teams,seed:window.seed,feet,samples,markers:clogs.shoes.length};
    })()""")
    p.close()
    return result

try:
    old = check(original)
    new = check(None)
    assert not any(old['feet'])
    assert len(new['feet']) == 24 and all(new['feet']), new['feet']
    assert new['markers'] == old['markers'] == 2
    for key in ('teams','seed','samples'):
        assert new[key] == old[key], key
    print('12 barefoot rigs, 2 field markers, identical teams, RNG and 121 kick samples')
finally:
    browser.close()
    pw.stop()
