"""Replay the same approach to the open edge in CPU and paired fixed-tick engines."""
import json, os, subprocess
from harness import page,run,browser,pw

# Deliberately independent world coordinates. Limits are geometry, not a copy
# of inSecondPocket. Columns are x,y,z, vx,vy,vz, observation ticks.
cases={
 'tile':(38,.42,36,0,0,0,32),
 'tile-pass':(39,.42,36,9,0,0,30),
 'dwell':(42.44,.42,37.985,2.9,0,0,160),
 'lip-rebound':(46.55,.42,33,-2,0,-12,12),
 'nearby':(46.29,.42,36,0,0,9,22),
 'low-wall':(43,.42,33,0,0,-13,12),
 'pillar':(40.375,.42,40,0,0,12,13),
 'inside':(46.441,.42,36,0,0,0,1),
 'outside':(46.439,.42,36,0,0,0,1),
 'grass':(44,3.6,43.7,0,0,12,12),
 'miss':(46,.42,36,9,0,0,35),
 'loaded':(46.2,.42,36,2,0,0,35),
 'inbound':(47.12,.42,36,-19,0,0,9),
 'airborne':(45,3,36,19,2,0,10),
 'edge':(46.44,.42,36,0,0,0,1),
 'choice':(46.2,.42,36,15,0,0,8),
 'pickup':(42,.42,36,0,0,0,2),
}
fn="""(mode,name,args,events)=>{
 online=null;netMode=mode;localSide=mode==='guest'?1:0;netSession={room:'pocket',subscriptions:[]};
 window.originalRoll??=randomPlay;randomPlay=window.originalRoll;
 openLineup();choosingLineup=false;
 const cpu=mode==='cpu';
 if(cpu)cpuSession={book:[[],[]]};
 else{beginOnline();online.live=true;online.seed=1972;online.observed=new Map();online.book=[[],[]]}
 // Match rosters and use reproducible catch trials on both clients.
 for(const player of teams.flat())Object.assign(player,{run:80,catch:80,accuracy:85,arm:80});
 const [x,y,z,vx,vy,vz,n]=args,b=ballState,trace=[];
 const now=gameTime();
 if(cpu){window.clock=now;Object.defineProperty(performance,'now',{configurable:true,value:()=>window.clock});}
 if(name==='loaded')for(let i=1;i<=3;i++)spawnRunner(basePoints[i].x,basePoints[i].z,i);
 beginRunning();
 const play=runningPlay;
 if(name==='choice')play.choice=true;
 if(name==='miss'||name==='pickup'){
  fielders[4].model.position.set(x-.2,0,z);
  randomPlay=()=>name==='miss'?.999999:0;
 }
 Object.assign(b,{active:true,phase:'hit',passedMinimum:true,groundTouched:true,fairLocked:true,result:'LIVE',reason:''});
 b.pos.set(x,y,z);b.vel.set(vx,vy,vz);
 let contact,decision,label,miss=false;
 for(let i=1;i<=900;i++){
  if(cpu){window.clock=now+i*1000/60;simulate(1/60,window.clock)}
  else{
   fixedStep();
   for(const event of events)if(event.tick===i)incoming(event);
  }
  miss||=b.fieldMissUntil.some(t=>t>0);
  if(!contact&&(b.wallHits||b.pillarHits||miss||possession))contact=[i,...b.pos.toArray()];
  if(!decision&&!b.active){
   decision=[i,...b.pos.toArray()];
   updateHud();label=[document.getElementById('call').textContent,document.querySelector('#resultFlash.show')?.textContent];
  }
  trace.push([b.phase,b.result,b.wallHits,b.pillarHits,...b.pos.toArray(),...b.vel.toArray(),
    ...runners.flatMap(r=>[r.base,r.target,r.model.position.x,r.model.position.z])]);
  if(!runningPlay||(!play.resolved&&i>=n)||possession)break;
 }
 updateHud();
 return {trace,decision,contact,miss,label,reason:b.reason,code:b.result,active:b.active,
   H:hits[0],score:match.score[0],line:matchBook()?.[0][0]||[],bases:runners.map(r=>r.base).sort(),
   resolved:!!play.resolved,events:online?.link.queue||[],corrected:online?.link.stats.corrections};
}"""
def play(p,mode,key,events=()):
 return run(p,'('+fn+')('+','.join(map(json.dumps,(mode,key,cases[key],events)))+')')

def brief(r):
 return {k:v for k,v in r.items() if k not in ('events','trace')}
def check(key,r,mode):
 desc=(key,mode,brief(r))
 assert not r['corrected'], desc
 if key in ('dwell','inside','miss','loaded','choice','grass'):
  double=key=='grass'
  label='2BASE HIT!' if double else 'HIT!'
  assert r['label']==[label,label] and r['H']==1 and r['resolved'] and not r['active'],desc
  assert r['bases']==([1,2,3] if key=='loaded' else [2] if double else [1]),desc
  assert r['score']==int(key=='loaded'),desc
  if mode!='guest':assert r['line'][1:4]==[1,1,int(double)] and r['line'][7]==0,desc
  if not double:assert '空洞' in r['reason'] and r['decision'][1]>46.44,desc
  if key=='miss':assert r['miss'] and r['contact'][1]<46.44,desc
  if key=='dwell':
   at=next(i for i,t in enumerate(r['trace'],1) if t[4]>46.44)
   assert 11<=r['decision'][0]-at<=13,desc
 else:
  assert r['H']==0 and not r['line'] and not r['resolved'],desc
  if key=='pickup':assert r['trace'][-1][0]=='field',desc
  else:assert not r['decision'] and r['active'],desc
  if key in ('low-wall','lip-rebound'):assert r['trace'][-1][2]==1 and r['trace'][-1][9]>0,desc
  if key=='lip-rebound':assert r['trace'][-1][4]<46.44,desc
  if key=='pillar':assert r['trace'][-1][3]==1 and r['trace'][-1][9]<0,desc
  if key=='tile-pass':assert r['trace'][-1][7]>7.9,desc

def compare(a,b,key):
 assert len(a)==len(b),key
 for tick,(x,y) in enumerate(zip(a,b),1):
  assert len(x)==len(y) and x[:4]==y[:4] and max(abs(l-r) for l,r in zip(x[4:],y[4:]))<1e-6,(key,tick,x,y)

baseline=os.environ.get('BASELINE')
audit={}
if baseline:
 p=page(source=subprocess.check_output(['git','show',baseline+':index.html']).decode())
 for key in cases:audit[key]={'before':play(p,'cpu',key)}
 p.close()
h,g=page(),page()
assert run(h,"""(()=>{
 const mouth=(x,z)=>inSecondPocket({x,z});
 const floorX=Math.max(...tilePoly.map(p=>p.x));
 return floorX<46.44&&ballInsideCourt({x:46.44,z:36})&&!ballInsideCourt({x:46.441,z:36})&&
   !mouth(46.44,36)&&mouth(46.441,36)&&mouth(47.26,36)&&!mouth(47.261,36)&&
   !mouth(46.6,32.019)&&mouth(46.6,32.021)&&mouth(46.6,43.949)&&!mouth(46.6,43.951)&&
   !mouth(46.6,TWO_BH_Z)&&!mouth(pE.x,pE.z);
})()""")
for key in cases:
 cpu=play(h,'cpu',key)
 host=play(h,'host',key)
 guest=play(g,'guest',key,host['events'])
 print(key,len(host['trace']),brief(host))
 for mode,r in zip(('cpu','host','guest'),(cpu,host,guest)):check(key,r,mode)
 compare(host['trace'],guest['trace'],key)
 if baseline:audit[key]['after']=cpu
if baseline and os.getenv('REPORT'):
 with open(os.environ['REPORT'],'w') as f:json.dump(audit,f,ensure_ascii=False)
print(len(cases),'cases, CPU and paired tick traces OK')
browser.close();pw.stop()
