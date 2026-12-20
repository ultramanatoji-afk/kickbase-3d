(()=>{
 online=null;netMode='host';localSide=1;netSession={room:'test',subscriptions:[]};
 openLineup();beginOnline();
 hostInput('pitch',[0,110,0],1,0);
 incoming({kind:'started',play:1,tick:0});
 for(let n=0;n<50;n++)fixedStep();
 const action={kind:'action',play:1,tick:46,data:{kind:'swing',value:[16,.1],at:performance.now(),shown:46}};
 for(const invalid of [{...action,play:0},{...action,tick:1,data:{...action.data,shown:1}},
  {...action,tick:900,data:{...action.data,shown:900}},{...action,data:{...action.data,at:NaN}}]){
  incoming(invalid);
  if(ballState.swingAttempted||online.scheduled.length)throw Error('invalid swing accepted');
 }
 const historical=online.history.find(h=>h?.tick===46);
 incoming(action);
 if(!ballState.swingAttempted||diag.input.z!==historical.pos.z||online.tick!==50)throw Error('rewind');
 const mark=swingStart;
 incoming(action);
 if(swingStart!==mark)throw Error('second swing');
 return 'rewind + invalid, previous, future and duplicate inputs';
})()
