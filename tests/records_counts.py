"""Exercise the actual plate completion hooks before final submission."""
from harness import browser,page,run,pw
p=page()
try:
 for innings in [3,5,7]:
  data=run(p,"""(()=>{
   netMode='host';localSide=0;netSession={room:'fixture',subscriptions:[],entry:Promise.resolve(false)};
   openLineup();beginOnline();settings.innings=%d;
   const settle=()=>{for(let i=0;i<2500&&runningPlay;i++)updateRunning(1/60,i*1000/60);if(runningPlay)throw Error('stuck')};
   const hit=kind=>{ballState.active=true;ballState.phase='hit';beginRunning();finishHitResult(kind,'test');settle()};
   for(let i=0;i<4;i++)finalizeCall('BALL','test');settle();
   hit('2BH');hit('HOME RUN');
   for(let i=0;i<9;i++)finalizeCall('STRIKE','test');
   updateMatch(1e10);
   for(let half=1;half<2*settings.innings;half++){
    for(let i=0;i<9;i++)finalizeCall('STRIKE','test');
    updateMatch(1e10);
   }
   return [online.book[0][0],match.score,hits,match.over,online.book[1].length];
  })()"""%innings)
  assert data==[[0,6,2,1,1,1,3,0],[3,0],[2,0],True,innings],data
  print('BB, 2BH, HR, K, end',innings,'OK')
finally:
 browser.close()
 pw.stop()
