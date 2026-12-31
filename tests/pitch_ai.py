"""Seeded decision distribution and trajectory risk without changing the count rules."""
from harness import page,run,pw,browser
p=page()
data=run(p,"""(()=>{
 const rows=[];
 for(const pitch of [42,74,98]){
  const a={pitch,control:74,slider:83,shoot:74};
  for(const [balls,strikes] of [[0,0],[0,2],[3,2]]){
   previousPitch=null;window.seed=4598;
   Object.assign(count,{balls,strikes});
   const row={pitch,balls,strikes,fast:0,slow:0,risky:0,curves:0,repeat:0};
   for(let i=0;i<180;i++){
    const last=previousPitch;
    const {speed,spin,aim}=choosePitch(a);
    if(!Number.isFinite(aim)||Math.abs(aim)>8||speed<70||speed>180)throw Error('invalid input');
    if(speed>=145)row.fast++;
    if(speed<100)row.slow++;
    if(spin)row.curves++;
    if(last?.speed>=145&&speed>=145)row.repeat++;
    if(previewPitch(a,speed,aim,spin).risk>.5)row.risky++;
   }
   rows.push(row);
  }
 }
 return rows
})()""")
for i in range(0,len(data),3):
 even,finish,full=data[i:i+3]
 print(even,finish,full)
 assert even['slow'] and even['curves'] and finish['fast']>even['fast']
 assert full['fast']==full['slow']==full['risky']==0
 assert finish['repeat']<finish['fast']/2
# An A arm must have a strike option besides a slider at full speed.
assert run(p,"""(()=>{
 const a={pitch:91,control:74,slider:74,shoot:74};
 const max=spin=>previewPitch(a,180,0,spin);
 return max(-1).min>=3&&max(1).min>=3&&max(0).risk>.5;
})()""")
# Outside every collision volume, a rolling ball moving away must resolve as
# the same single as its eventual stopped position. Returning balls stay live.
print(run(p,"""(()=>{
 const rolls=[];
 for(const [x,y,vx] of [[50,.42,4],[50,.42,.1],[50,.42,-4],[50,2,4],[32,.42,4]]){
  resetMatch();choosingLineup=false;beginRunning();
  const b=ballState;
  Object.assign(b,{phase:'hit',active:true,groundTouched:true,passedMinimum:true,fairLocked:true});
  b.pos.set(x,y,27);b.vel.set(vx,0,0);updateBall(1/60,gameTime());
  rolls.push([b.active,hits[0],b.result]);
 }
 if(JSON.stringify(rolls[0])!==JSON.stringify(rolls[1])||rolls[0][1]!==1||
    rolls.slice(2).some(([active,h])=>!active||h))throw Error(JSON.stringify(rolls));
 return rolls
})()"""))
browser.close()
pw.stop()
