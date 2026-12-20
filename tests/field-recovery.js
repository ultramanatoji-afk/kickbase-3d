// Seed an in-progress throw on both sides, then inject a wrong guest catch,
// runner command and out count. Exercise the host correction before any boundary.
(()=>{
 resetMatch();
 const b=ballState;
 b.active=true;b.phase='hit';b.passedMinimum=true;
 spawnRunner(basePoints[1].x,basePoints[1].z,1);
 beginRunning();
 holdBall(fielders[0]);
 anticipateCovers(possession,1/60,gameTime());
 if(netMode==='host'){
  online.live=true;online.signature='';
  updateEvents('hit');
  return online.link.queue.at(-1).data;
 }
 holdBall(fielders[1]);retireRunner(runningPlay.batter,'test');count.outs=2;runners[0].target=3;
 return true;
})()
