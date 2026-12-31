"""Full games. Host simulation uses scripted inputs on both sides without transport."""
from harness import page,run,browser,pw,root
import os,json,subprocess,sys
cases={'AS':(91,98,74),'ES':(57,98,74),'GS':(42,98,74),'FA':(49,91,74),'GG':(42,42,74),'SS':(98,98,74),'SG':(98,42,74),'FC':(49,74,74),'FCfast':(49,74,98),'GSfast':(42,98,98)}
groups=os.getenv('TEAM_CASES','').split(',')
for ref in sys.argv[1:]:
 for group in groups:
  p=page(source=None if ref=='current' else subprocess.check_output(['git','show',ref+':index.html']).decode())
  for mode in os.getenv('MODES','cpu,host').split(','):
   for length in (3,5,7):
    for seed in range(int(os.getenv('FIRST',0)),int(os.getenv('FIRST',0))+(int(os.getenv('GAMES',3)) if length==7 else int(os.getenv('SHORT',3)))):
     data=run(p,"""(()=>{
      const [mode,n,seed0,plan,ratings]=CONFIG,orig=nextBatter,clock=performance.now,events=[];
      let t=10000,trigger,offset,lift;
      try{
       performance.now=()=>t;window.seed=881+seed0;netMode=mode;online=null;localSide=0;resetMatch();choosingLineup=false;settings.innings=n;
       if(ratings){
        const [power,contact,run]=ratings;
        for(const a of teams[0])Object.assign(a,{power,contact,run});
       }
       nextBatter=(h,k)=>{events.push([match.side,match.inning,h?k==='HOME RUN'?'HR':k==='2BH'?'2BH':'H':k||'-',batterAbility().power,runningPlay?.retired?.size||0]);orig(h,k)};
       for(let tick=0;!match.over&&tick<900000;tick++){
        if(!runningPlay&&!ballState.active){
         t+=11000;nextPitchAt=0;updateMatch(t);if(match.over)break;
         trigger=5.25+(Math.random()+Math.random()-1)*2.3;offset=(Math.random()-.5)*1.7;lift=Math.random()<.66?0:Math.random()*.93;
         aimSlider.value=(Math.random()-.5)*10;speedSlider.value=90+Math.random()*55;selectSpin(tick%3-1);
         if(plan)speedSlider.value=plan==='mix'?(count.balls>=2?120:count.strikes===2?165:[90,120,150][tick%3]):+plan;
         if(mode==='cpu'&&!match.side){cpuAt=0;updateOpponent(t)}else startPitch();
        }
        if((mode==='host'||!match.side)&&['pitch','through'].includes(ballState.phase)&&ballState.pos.z<=trigger&&!ballState.swingAttempted){
         const x=ballState.pos.x;
         if(x>strikeLeft-.5&&x<strikeRight+.5){kicker.position.x=KICKER.x=Math.min(BATTER_CENTER+5,Math.max(BATTER_CENTER-5,x+offset));startSwing(lift,t)}
        }
        if((mode==='host'||match.side)&&possession&&!relay&&runningPlay&&t-heldSince>250&&runners.some(runnerMoving)){
         const c=defensiveChoice(possession);if(c) c.stage==='runner'?startRunnerThrow(c.target):startRelay(c.b);
        }
        t+=1000/60;simulate(1/60,t);
       }
       if(!match.over)throw Error('timeout '+[match.inning,match.side,ballState.phase]);
       return {mode,n,seed0,score:match.score,lines:match.lines,hits,events};
      }finally{nextBatter=orig;performance.now=clock}
     })()""".replace('CONFIG',json.dumps([mode,length,seed,os.getenv("PITCH_PLAN"),cases[group] if group else None])))
     print(json.dumps(dict(ref=ref,**({"group":group} if group else {}),**data)),flush=True)
  p.close()
browser.close();pw.stop()
