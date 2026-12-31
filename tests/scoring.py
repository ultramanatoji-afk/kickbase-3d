"""Run scoring through the actual game, UI and checkpoint paths."""
from harness import page, run, browser, pw, json
h,g=page(),page()
h.set_viewport_size(dict(width=844,height=390))
h.click('#titleCpu')
assert h.input_value('#innings')=='7'
h.click('#defenseTab')
h.click('#lineupHome')
assert h.is_visible('#titleScreen')
h.click('#titleCpu')
h.select_option('#innings','3')
h.click('#lineupStart')
assert run(h,'settings.innings===3')
print('landscape',h.evaluate("""['scoreboard','scoreTable','oneHandPad','inningsScroll'].map(id=>{
 const e=document.getElementById(id),r=e.getBoundingClientRect();
 if(!r.height||r.bottom>innerHeight||r.right>innerWidth)throw Error(id);
 return [id,r.width,r.height,e.scrollWidth]
})"""))
assert h.evaluate("timing.getBoundingClientRect().top>=scoreboard.getBoundingClientRect().bottom")
h.on('dialog',lambda d:d.accept())
h.click('#newMatch');h.click('#lineupHome')
assert h.is_visible('#titleScreen')
h.click('#titleCpu');h.click('#lineupStart')
for n in (3,5,7):
 print(run(h,"""(()=>{
 const cases=[],ok=(v,k)=>{if(!v)throw Error(k+' '+JSON.stringify([match,hits]));cases.push(k)};
 const start=()=>{resetMatch();settings.innings=%d;match.inning=settings.innings;match.side=1;match.lines[1][match.inning-1]=0};
 const load=()=>{for(let i=1;i<4;i++)spawnRunner(basePoints[i].x,basePoints[i].z,i)};
 const hit=kind=>{ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult(kind,'test')};
 const settle=()=>{for(let i=0;i<3000&&runningPlay;i++)updateRunning(1/60,i*1000/60);if(runningPlay)throw Error('stuck')};
 start();match.side=0;match.score[1]=1;count.outs=3;updateMatch(1e10);
 ok(match.over&&match.lines[1].at(-1)==='X'&&scoreTableHTML().includes('>x<'),'skip');
 start();count.outs=3;updateMatch(1e10);
 ok(match.inning===settings.innings+1&&!match.side&&!count.outs&&!runners.length&&!match.over,'extra');
 match.inning=1001;match.lines[0][1000]=0;renderMatch();
 ok(validScore(match)&&document.querySelector('#scoreTable tr').cells.length===1004&&document.getElementById('inningsScroll').scrollLeft>0,'long');
 start();load();hit('HOME RUN');settle();
 ok(match.over&&match.score[1]===4&&teamHits(1)===1&&scoreTableHTML().includes('>4x<'),'grand slam');
 ok(!document.querySelector('#resultsByTeam,#batterLine,#finalStats,#batTotals,#history'),'no individual UI');
 start();match.inning++;load();hit('2BH');settle();
 ok(match.over&&match.score[1]===1&&teamHits(1)===1,'walkoff double');
 start();load();for(let i=0;i<4;i++)finalizeCall('BALL','test');
 ok(document.querySelector('#resultFlash.show')?.textContent==='WALK','walk banner');settle();
 ok(match.over&&!teamHits(1),'walkoff BB');
 start();ballState.active=true;ballState.phase='hit';beginRunning();registerFoul('test');
 ok(!teamHits(1)&&match.order[1]===0,'foul');
 finalizeCall('STRIKE','test');finalizeCall('STRIKE','test');
 ok(!teamHits(1)&&count.outs===1&&match.order[1]===1,'K');
 start();beginRunning();runningPlay.error=true;holdBall(fielders[0]);
 const r=runningPlay.batter;r.model.position.set(basePoints[1].x,0,basePoints[1].z);r.base=r.target=1;
 closeFieldPlay();settle();ok(!teamHits(1),'error');
 ok(document.getElementById('resultFlash').textContent==='ERROR!','error label');
 for(const [flag,plate] of [['forceOut','FC'],['choice','FC'],['advanced','HIT']]){
  start();beginRunning();const p=runningPlay;p.batter.base=1;p[flag]=true;p.retired.add({});
  scoreField(p);scoreField(p);updateHud();
  ok(p.scoredPlate===plate&&teamHits(1)===Number(plate==='HIT')&&match.order[1]===1&&
     document.getElementById('resultFlash').textContent==='OUT!'&&document.getElementById('call').textContent==='OUT!',flag);
 }
 start();match.score[0]=10;hit('SINGLE');settle();
 for(let i=0;i<12;i++)finalizeCall('STRIKE','test');
 hit('HOME RUN');settle();
 ok(teamHits(1)===2&&teamHits(0)===0,'single and HR');
 start();count.outs=2;load();beginRunning();holdBall(fielders[0]);
 const lead=runners.find(r=>r.base===3);lead.base=lead.target=4;updateRunning(1/60,1);
 retireRunner(runningPlay.batter,'force');updateMatch(1e10);
 ok(!match.over&&!match.score[1]&&!teamHits(1),'third out rollback');
 start();ok(!teamHits(1)&&match.order[1]===0,'reset');return cases
})()"""%n))
 for i,p in enumerate((h,g)):
  run(p,f"online=null;netMode='{['host','guest'][i]}';localSide={i};netSession={{room:'test',subscriptions:[]}};openLineup();beginOnline();true")
 state=run(h,"""(()=>{
 settings.innings=%d;ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult('HOME RUN','test');
 for(let i=0;i<2000&&runningPlay;i++)updateRunning(1/60,i);
 updateHud();return checkpoint()})()"""%n)
 assert state['hits']==[1,0] and 'book' not in state
 run(g,"restoreState("+json.dumps(state)+");true")
 compare="[hits,settings.innings,scoreTableHTML()]"
 assert run(h,compare)==run(g,compare)
 run(g,"hits.fill(0);restoreState("+json.dumps(state)+");true")
 assert run(h,compare)==run(g,compare)
 # Advance every half through real strikeout calls; settle tied regulation
 # with a home run in the bottom of the second extra inning.
 final=run(h,"""(()=>{
 openLineup();beginOnline();settings.innings=%d;
 const halves=(settings.innings+1)*2+1;
 for(let i=0;i<halves;i++){
  for(let k=0;k<9;k++)finalizeCall('STRIKE','test');
  updateMatch(1e10);
  if(match.over||count.outs||runners.length)throw Error('bad change');
 }
 ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult('HOME RUN','test');
 for(let i=0;i<2000&&runningPlay;i++)updateRunning(1/60,i);
 if(!match.over||match.inning!==settings.innings+2||teamHits(1)!==1)throw Error('extra');
 return checkpoint()
 })()"""%n)
 run(g,"restoreState("+json.dumps(final)+");true")
 for p in (h,g):
  assert run(p,'match.over&&match.score[1]===1&&teamHits(1)===1')
 assert h.inner_text('#summaryTitle')=='LOSE' and g.inner_text('#summaryTitle')=='WIN'
 for selector in ['#summaryTable']:
  assert h.text_content(selector)==g.text_content(selector)
 print(n,'extra innings and team hit totals OK')
 run(h,"online=null;netSession=null;netMode='cpu';true")
 print(n,'online recovery OK')
run(h,'resetMatch();match.inning=7;match.side=1;addRun();updateMatch(1e10);true')
h.click('#summaryHome')
assert h.is_visible('#titleScreen')
browser.close()
pw.stop()
