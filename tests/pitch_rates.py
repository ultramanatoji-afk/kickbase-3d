"""Cross-check the preview against 3,900 actual windups at different frame rates."""
from harness import browser,pw,page,run
p=page()
rows=run(p,"""(()=>{
 netMode='cpu';localSide=1;resetMatch();choosingLineup=false;
 const rows=[],save=detectPlayerContact,call=classifyPitch;let zone;
 classifyPitch=(sample=ballState)=>{zone=sample.bounces;return call(sample)};
 detectPlayerContact=()=>false;
 try{
 const a=fieldAbility(fielders[0]),b=ballState;
 window.seed=4805;
 for(const hz of [32,60,120]){
  let missed=0,errs=[],under=0,over=0;
  for(let i=0;i<1300;i++){
   const rating=()=>40+Math.floor(Math.random()*61);
   Object.assign(a,{pitch:rating(),slider:rating(),shoot:rating(),control:rating()});
   const percent=70+Math.floor(Math.random()*111),spin=i%3-1,aim=+(16*Math.random()-8).toFixed(1);
   speedSlider.value=percent;aimSlider.value=aim;selectSpin(spin);
   const pred=previewPitch(a,percent,aim,spin);
   b.active=false;nextPitchAt=0;startPitch();let t=windupStart;
   for(let j=0;j<hz&&b.phase==='windup';j++){
    t+=1000/hz;updatePitcherAnim(t);updateBall(1/hz,t);
   }
   const pos=b.pos.toArray();
   for(let k=1;b.phase==='pitch'&&k<=500;k++)updateBall(1/hz,t+k*1000/hz);
   if(!b.pendingCall)throw Error('zone');
   if(zone<pred.min||zone>pred.max){
    missed++;
    if(errs.length<2)errs.push([pos,percent,aim,spin,zone,pred]);
   }
   if(zone<3&&pred.risk<=.5)under++;
   if(zone>=3&&pred.risk>.5)over++;
  }
  rows.push({hz,missed,under,over,errs});
 }
 }finally{detectPlayerContact=save;classifyPitch=call}
 return rows
})()""")
browser.close()
pw.stop()
for row in rows:
 print(row)
 assert not row['missed'],row
