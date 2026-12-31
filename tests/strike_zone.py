"""Production three.js geometry and continuous plate calls in a real Chromium renderer."""
from harness import browser,page,run,pw
import json
p=page()
try:
 result=run(p,"""(()=>{
 const check=(v,msg)=>{if(!v)throw Error(msg)};
 const V=THREE.Vector3,r=BALL_RADIUS,z=strikeZ;
 const bounds=clogs.shoes.map(m=>new THREE.Box3().setFromObject(m));
 check(TILE===1&&floor.material.map.repeat.x===1/TILE&&floor.material.map.repeat.y===1/TILE,'tile');
 check(bounds[0].max.x===strikeLeft&&bounds[1].min.x===strikeRight&&
  Math.abs(strikeRight-strikeLeft-10*TILE)<1e-12&&strikeCenter===16&&z===5.56,'ten tiles');
 check(KICKER.x===16.12&&BATTER_CENTER===16.12&&pitcherPos.x===16.01,'fixed actors');
 // Query the actual unwrapped floor UVs along Z=5.56. Texture wrap seams
 // sit at integer U, independently of the declared width of the strike zone.
 floor.updateMatrixWorld(true);
 const map=floor.material.map;map.updateMatrix();
 const uAt=x=>{
  const ray=new THREE.Raycaster(new V(x,1,z),new V(0,-1,0));
  return ray.intersectObject(floor,false)[0].uv.applyMatrix3(map.matrix).x;
 };
 for(let i=0;i<=10;i++)check(Math.abs(uAt(bounds[0].max.x+i*TILE)-(11+i))<1e-8,'seam '+i);
 check(Math.abs(uAt(bounds[1].min.x)-21)<1e-8,'right seam');
 check(ball.geometry.parameters.radius===r&&r===.42,'physical radius');
 const v=clogs.shoes[0].geometry.attributes.position;
 const vertex=(j,i)=>new V().fromBufferAttribute(v,i).applyMatrix4(clogs.shoes[j].matrixWorld);
 let tangent=false;
 for(let i=0;i<v.count;i++){
  const a=vertex(0,i),b=vertex(1,i);
  check(Math.abs(a.x+b.x-2*strikeCenter)<1e-8&&a.z===b.z&&a.y===b.y,'symmetry');
  if(Math.abs(a.x-strikeLeft)<1e-8&&Math.abs(a.z-z)<1e-8)tangent=true;
 }
 check(tangent,'medial support must lie on the plate plane');
 const s={planes:0,passes:0,sweeps:0,contacts:0,late:0,swings:0,fps:0,bounds};
 for(const sign of [-1,1]){
  const edge=sign<0?strikeLeft:strikeRight;
  const point=(d,y=r,w=z)=>new V(edge+sign*d,y,w);
  const clip=(a,b=a)=>touchesClog(a.x,a.y,a.z,b);
  check(clip(point(.28))&&!clip(point(-r-.001))&&!clip(point(.28,.87)),'real profile');
  const a=point(.29,.48,z+2),b=point(.29,.48,z-2);
  check(!clip(a)&&!clip(b)&&clip(a,b)&&clip(b,a),'tunneling');
  // Locate the exact inner limit independently, from the rendered triangles.
  let low=-r,high=.1;
  for(let i=0;i<32;i++){
   const d=(low+high)/2,q=new V(d,r,0),near=new V();
   if(clogs.faces.some(face=>face.closestPointToPoint(q,near).distanceTo(q)<=r))high=d;
   else low=d;
  }
  check(clip(point(high+.00001))&&!clip(point(low-.00001)),'tangent');
  for(const speed of [70,125,180])for(const spin of [-1,0,1]){
   const pitcher={pitch:100,control:100,slider:100,shoot:100};
   const dt=PITCH_DT,dz=pitchSpeed(pitcher,speed)*dt;
   // Isolate plane interpolation. The lateral speed intentionally crosses
   // the outermost 1 mm in opposite directions for the two breaking balls.
   function cross(d,y,n,vy=0,f=.42){
    const dx=spin*1.6*dt;
    const q={pos:point(d,y,z+f*dz),vel:new V(dx/dt,vy,-dz/dt),pitchSpin:curveStrength(pitcher,spin),
     bounces:n,spinContactTime:.2,phase:'pitch',reading:{}};
    q.pos.x-=dx*f;advancePitch(q,dt);
    check(q.phase==='through'&&Math.abs(q.reading.x-(edge+sign*d))<1e-9,'wrong plane');
    return q;
   }
   for(const n of [1,2,3,4,6]){
    for(const d of [-5,-.05,0,.001,.20,.419999,.42,.420001,.65]){
     const q=cross(d,1,n);
     check(q.pendingCall[0]===(n>=3&&d<=r?'STRIKE':'BALL'),'boundary '+[n,d,speed,spin]);
     s.planes++;
    }
    for(const d of [.28,high+.02,-.421]){
     const q=cross(d,r,n,.10);
     check((q.pendingCall[1]===CLOG_CONTACT)===(d>-.421),'contact/near miss');
     check((q.pendingCall[0]==='STRIKE')===(d===-.421&&n>=3),'contact priority');
     s.contacts++;
    }
   }
   for(const height of [.42,.68,.87,1.02]){
    let flips=0,previous='STRIKE';
    for(let i=-500;i<=500;i++){
     const out=cross(i/1000,height,3).pendingCall[0];
     if(previous!==out)flips++;
     previous=out;s.sweeps++;
    }
    check(flips===1&&previous==='BALL','non-monotone '+[height,speed,spin,sign,flips]);
   }
   // The floor impact is within the same substep as the strike plane.
   check(cross(-5,r+.005,2,-3,.2).pendingCall[0]==='BALL','bounce after plane');
   check(cross(-5,r+.005,2,-3,.8).pendingCall[0]==='STRIKE','bounce before plane');
   const late=cross(.21,bounds[1].max.y+r+.04,3,-10);
   check(late.pendingCall[0]==='STRIKE','initially clear');
   for(let j=0;j<20;j++)advancePitch(late,dt);
   check(late.pendingCall[1]===CLOG_CONTACT,'late contact not kept ');s.late++;
   for(const hz of [30,60,120]){
    for(const swing of [false,true]){
     resetMatch();localSide=0;choosingLineup=false;const b=ballState;
     Object.assign(fieldAbility(fielders[0]),pitcher);
     kicker.position.x=KICKER.x=strikeCenter-5*sign;
     selectedSpin=spin;speedSlider.value=speed;aimSlider.value=8*(spin||sign);
     window.seed=56211;nextPitchAt=0;startPitch();
     let now=windupStart;
     for(let frame=0;frame<700&&b.active;frame++){
      now+=1000/hz;
      if(swing&&b.phase==='pitch'&&!b.swingAttempted)startSwing(0,now);
      updatePitcherAnim(now);updateBall(1/hz,now);
     }
     check(!b.active&&b.pendingCall&&b.pendingCall[0]==='BALL','outside '+[speed,spin,sign,hz,b.result]);
     check(b.result===(swing?'STRIKE':'BALL'),'swing priority');s.swings+=+swing;
    }
   }
   // Full deliveries: no synthetic crossing or contact. Compare the same
   // release and control error at three refresh rates, including curved paths.
   for(const aim of [0,4.6,4.9,5,5.1,5.4]){
    let first;
    for(const hz of [30,60,120]){
     resetMatch();localSide=0;choosingLineup=false;
     Object.assign(fieldAbility(fielders[0]),pitcher);
     const b=ballState;
     kicker.position.x=KICKER.x=strikeCenter-5*sign;
     speedSlider.value=speed;aimSlider.value=sign*aim;selectSpin(spin);
     window.seed=4522;nextPitchAt=0;startPitch();let t=windupStart;
     for(let k=0;b.active&&k<700;k++){
      t+=1000/hz;updatePitcherAnim(t);updateBall(1/hz,t);
     }
     const outcome=JSON.stringify([b.result,b.reason]);
     check(!b.active&&['BALL','STRIKE'].includes(b.result),'live '+[sign,speed,spin,aim,hz,b.result]);
     if(first)check(first===outcome,'fps '+[first,outcome,speed,spin,aim,hz]);
     else first=outcome;
     s.passes++;s.fps+=+(hz!==30);
    }
   }
  }
 }
 return s;
})()""")
 print(json.dumps(result,ensure_ascii=False))
finally:
 browser.close()
 pw.stop()
