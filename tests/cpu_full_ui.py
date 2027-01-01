"""Start, play and finish CPU games. Advance the clock only between real UI inputs."""
from collections import Counter
from harness import page, run, browser, pw

# The harness disables the normal animation callback. Do not set a score,
# inject decisions or skip a pitch. Stop at the next user input or summary.
NEXT = """(()=>{
 for(let k=0;k<6000;k++){
  window.t+=1000/60;
  simulate(1/60,t);
  if(match.over)return ['summary',match.inning,match.score,hits];
  if(halfEnding)continue;
  if(match.side===localSide){
   if(['pitch','through'].includes(ballState.phase)&&ballState.pos.z<5.4&&!ballState.swingAttempted){
    updateHud();
    return ['pad',Math.max(.08,Math.min(.92,.50-.42*(ballState.pos.x-BATTER_CENTER)/BATTER_X_RANGE))];
   }
  }else{
   if(!ballState.active&&!runningPlay&&!waitingForPitch(t)){
    updateHud();return ['pitch'];
   }
   if(runningPlay&&possession&&!relay&&runners.some(runnerMoving)&&t-heldSince>300){
    const c=defensiveChoice(possession);
    if(c){
     updateHud();return ['throw',c.stage==='runner'?'#throwRunner':'[data-throw="'+c.b+'"]'];
    }
   }
  }
 }
 throw Error('no control '+[match.inning,match.side,ballState.phase,count.outs]);
})()"""


def complete_game(n, side):
    p = page()
    p.set_default_timeout(7000)
    p.set_viewport_size(dict(width=844, height=390))
    run(p, "window.t=10000;Object.defineProperty(performance,'now',{value:()=>window.t});true")
    p.click('#titleCpu')
    p.select_option('#innings', str(n))
    p.select_option('#firstChoice', str(side))
    p.click('#lineupStart')
    taps = Counter()
    for _ in range(750):
        action, *data = run(p, NEXT)
        taps[action] += 1
        if action == 'summary':
            inning, score, hits = data
            assert p.is_visible('#matchSummary') and inning >= n and score[0] != score[1]
            assert p.inner_text('#summaryTitle') == ('WIN' if score[side] > score[1-side] else 'LOSE')
            assert [int(p.inner_text('#summary'+t)) for t in 'AB'] == score
            totals = p.eval_on_selector_all('#summaryTable tr', 'rows=>rows.slice(1).map(r=>[+r.cells[r.cells.length-2].textContent,+r.cells[r.cells.length-1].textContent])')
            assert totals == [list(t) for t in zip(score, hits)]
            assert taps['pad'] and taps['pitch']
            p.click('#summaryHome')
            assert p.is_visible('#titleScreen')
            print(n, inning, score, hits, dict(taps))
            p.close()
            return
        if action == 'pad':
            r = p.locator('#oneHandPad').bounding_box()
            p.mouse.click(r['x']+data[0]*r['width'], r['y']+r['height']*.56)
        elif action == 'pitch':
            p.click('#pitchBtn')
        else:
            assert action == 'throw'
            p.click(data[0])
    raise AssertionError('did not finish')


try:
    for n in (3, 5, 7):
        complete_game(n, int(n == 5))
finally:
    browser.close()
    pw.stop()
