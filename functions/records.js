// Private aggregate for small, invitation-only groups. All changes within one RTDB transaction.
import {createHash, randomBytes} from 'node:crypto';
export const digest=s=>createHash('sha256').update(s).digest('hex');
export const randomId=()=>randomBytes(24).toString('base64url');
export function check(condition){
 if(!condition)throw new Error('invalid request');
}
function nameOf(value){
 check(typeof value==='string');
 const name=value.trim().normalize('NFC');
 check(name.length>0&&[...name].length<=16&&!/[\p{Cc}\p{Cf}]/u.test(name));
 return name;
}
function residence({tower,floor,room}){
 if(tower==='none'){
  check(floor==null&&room==null);
  return {tower};
 }
 check((tower==='A'||tower==='B')&&Number.isInteger(floor)&&floor>=8&&floor<=(tower==='A'?38:27));
 check([1,2,3].some(n=>room===tower+n));
 return {tower,floor,room};
}
const int=n=>Number.isSafeInteger(n)&&n>=0&&n<=10000;
function total(rows){
 const out={innings:0,runs:0,pa:0,hits:0,doubles:0,hr:0,bb:0,k:0,rbi:0};
 for(const row of rows){
  if(row==='X')continue;
  check(Array.isArray(row)&&row.length===8&&row.every(int));
  const [runs,pa,hits,doubles,hr,bb,k,errors]=row;
  check(doubles+hr<=hits&&hits+bb+k<=pa&&hr<=runs&&runs<=pa-k&&errors<=runs-hr);
  out.innings++;
  for(const [key,n] of Object.entries({runs,pa,hits,doubles,hr,bb,k,rbi:runs-errors}))out[key]+=n;
 }
 out.ab=out.pa-out.bb;
 return out;
}
export function validate({innings,rows,score,hits,over}){
 check(over===true&&[3,5,7].includes(innings)&&[rows,score,hits].every(x=>Array.isArray(x)&&x.length===2));
 const [a,b]=rows;
 check(Array.isArray(a)&&Array.isArray(b)&&a.length===b.length&&a.length>=innings);
 const totals=rows.map(total);
 let diff=0;
 for(let i=0;i<a.length;i++){
  check(a[i]!=='X');
  diff+=a[i][0];
  const last=i===a.length-1;
  if(b[i]==='X')check(last&&diff<0);
  else{
   check(i+1<innings||diff>=0);
   diff-=b[i][0];
  }
  if(i+1>=innings)check(last?diff!==0:diff===0);
  for(const row of [a[i],b[i]]){
   if(row==='X')continue;
   const [runs,pa,h,,,bb,k]=row;
   const walkoff=last&&row===b[i]&&diff<0;
   // Completed half innings consume three outs, with at most three stranded runners.
   check(pa-runs>=(walkoff?0:3)&&pa-runs<=(walkoff?5:6)&&k<=(walkoff?2:3));
   check(runs<=pa-k&&h+bb<=runs+6);
  }
 }
 totals.forEach((v,i)=>check(v.runs===score[i]&&v.hits===hits[i]));
 return totals;
}
function add(obj,delta){
 for(const [key,v] of Object.entries(delta))obj[key]=(obj[key]||0)+v;
}
function commit(db,m,totals){
 for(let i=0;i<2;i++){
  const id=m.sides[i],other=m.sides[1-i],t=totals[i],opp=totals[1-i];
  const won=t.runs>opp.runs?1:0;
  const s=db.stats[id]??={};
  const record={games:1,wins:won,losses:1-won};
  add(s,{...record,...t,defense:opp.innings,so:opp.k,walks:opp.bb,allowed:opp.runs,against:opp.hits,homers:opp.hr});
  s.streak=won?(s.streak||0)+1:0;
  s.best=Math.max(s.streak,s.best||0);
  s.rate=s.wins/s.games;s.avg=s.ab?s.hits/s.ab:0;s.per=s.runs/s.innings;
  const rivals=db.rivals[id]??={};
  add(rivals[other]??={},record);
 }
}
function ranking(db,id,{metric,page=0}){
 check(['wins','rate','hits','hr','avg','rbi','so','best'].includes(metric)&&int(page));
 const list=Object.entries(db.stats).filter(([,s])=>(metric!=='avg'||s.ab>=20)&&(metric!=='rate'||s.games>=5))
  .sort(([a,x],[b,y])=>y[metric]-x[metric]||a.localeCompare(b));
 let rank=0,mine=null,previous;
 const rows=[];
 list.forEach(([key,s],i)=>{
  if(previous!==s[metric])rank=i+1;
  previous=s[metric];
  if(id===key)mine=rank;
  if(i>=page*20&&i<page*20+20)rows.push({rank,name:db.names[key],games:s.games,value:previous,self:id===key});
 });
 return {rows,mine,more:list.length>(page+1)*20};
}
export function apply(db,ctx,q){
 const {uid,now,nonce,room}=ctx;
 const user=digest(uid);
 for(const k of ['owners','profiles','homes','names','stats','rivals','transfers','matches'])db[k]??={};
 db.version??=1;check(db.version===1);
 const id=db.owners[user];
 if(q.op==='ranking')return ranking(db,id,q);
 if(q.op==='me'){
  if(!id)return {registered:false};
  return {registered:true,name:db.names[id],home:db.homes[id],stats:db.stats[id]||{},
   rivals:Object.entries(db.rivals[id]||{}).map(([key,s])=>({name:db.names[key],...s}))};
 }
 if(q.op==='register'){
  check(!id);
  const name=nameOf(q.name),home=residence(q.home);
  db.owners[user]=nonce;db.profiles[nonce]={owner:user,created:now};
  db.names[nonce]=name;db.homes[nonce]=home;
  return {ok:true};
 }
 if(q.op==='redeem'){
  check(!id&&typeof q.code==='string'&&/^[\w-]{32}$/.test(q.code));
  const target=digest(q.code);
  const key=Object.keys(db.transfers).find(k=>db.transfers[k].hash===target);
  check(key&&db.transfers[key].until>now);
  const profile=db.profiles[key];
  delete db.owners[profile.owner];delete db.transfers[key];
  db.owners[user]=key;profile.owner=user;
  return {ok:true};
 }
 if(!id&&q.op==='join')return {eligible:false};
 check(id);
 if(q.op==='rename'){db.names[id]=nameOf(q.name);return {ok:true}}
 if(q.op==='issue'){
  const until=now+15*60*1000;
  db.transfers[id]={hash:digest(nonce),until};
  return {code:nonce,until};
 }
 if(q.op==='delete'){
  delete db.owners[user];
  for(const key of ['names','profiles','homes','stats','rivals','transfers'])delete db[key][id];
  for(const r of Object.values(db.rivals))delete r[id];
  for(const [key,m] of Object.entries(db.matches)){
   if(m.sides?.includes(id))db.matches[key]={deleted:true};
  }
  return {ok:true};
 }
 check(typeof q.room==='string'&&/^4a42[a-f0-9]{28}$/.test(q.room));
 const key=digest(q.room);
 if(q.op==='join'){
  check(room&&[room.host,room.guest].includes(uid)&&room.host!==room.guest&&
   [room.host,room.guest].every(v=>typeof v==='string')&&room.createdAt<=now&&now-room.createdAt<3600000);
  const pair=[room.host,room.guest].map(v=>db.owners[digest(v)]);
  if(!pair.every(Boolean))return {eligible:false};
  check(q.side===0||q.side===1);
  if(pair[q.side]!==id)pair.reverse();
  const m=db.matches[key]??={sides:pair,created:now};
  check(!m.deleted&&!m.done&&pair.every((v,i)=>m.sides[i]===v));
  (m.joined??={})[id]=true;
  return {eligible:true};
 }
 check(q.op==='finish');
 const m=db.matches[key];
 check(m&&!m.deleted&&m.sides.includes(id)&&m.sides.every(k=>m.joined[k]));
 const totals=validate(q.result);
 const fingerprint=digest(JSON.stringify([q.result.innings,q.result.rows]));
 if(m.done){check(m.hash===fingerprint);return {status:'saved'}}
 check(now-m.created<=86400000&&!m.conflict);
 if(m.hash&&m.hash!==fingerprint){m.conflict=true;return {status:'conflict'}}
 m.hash=fingerprint;
 if(!m.first||m.first===id){m.first=id;return {status:'waiting'}}
 commit(db,m,totals);
 m.done=now;m.score=q.result.score;
 return {status:'saved'};
}
