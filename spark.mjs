// Spark uses the game's existing Auth and RTDB instances.
export const limits={"rate":5,"avg":20};
export const metrics={wins:'勝利数',rate:'勝率',hits:'安打数',hr:'本塁打数',avg:'打率',so:'奪三振数',best:'最大連勝数'};
export function check(ok){if(!ok)throw Error('invalid record')}
export function profile(name,home,listed,pid){
 check(typeof name==='string'&&typeof listed==='boolean'&&/^[a-f0-9]{32}$/.test(pid));
 name=name.normalize('NFC').trim();
 check(name.length&&[...name].length<=16&&!/[\p{Cc}\p{Cf}]/u.test(name));
 const {tower,floor,room}=home;
 if(tower==='none')check(floor==null&&room==null);
 else check(['A','B'].includes(tower)&&Number.isInteger(floor)&&floor>=8&&floor<=(tower==='A'?38:27)&&[1,2,3].some(n=>room===tower+n));
 return {pid,name,listed,home:tower==='none'?{tower}:{tower,floor,room}};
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
const hex=bytes=>Array.from(bytes,v=>v.toString(16).padStart(2,'0')).join('');
export async function proposal(result,pid){
 const [a,b]=validate(result);
 const bytes=new TextEncoder().encode(JSON.stringify([result.innings,result.rows]));
 const hash=hex(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes)));
 return {author:pid,hash,mode:String(result.innings),a,b};
}
export function displayStats(s={}){
 return {...s,losses:s.games-s.wins||0,ab:s.pa-s.bb||0,avg:s.hits/(s.pa-s.bb)||0,rate:s.wins/s.games||0,per:s.runs/s.innings||0};
}
export function increment(old={},mine,other){
 const win=+(mine.runs>other.runs);
 const s={...old};
 for(const [k,v] of Object.entries({...mine,games:1,wins:win,so:other.k,walks:other.bb,allowed:other.runs,defense:other.innings,against:other.hits,homers:other.hr}))s[k]=(old[k]||0)+v;
 s.streak=win?(old.streak||0)+1:0;s.best=Math.max(old.best||0,s.streak);
 return s;
}
export function listing(user,s){
 if(!user?.listed||!s?.games)return null;
 const stats=displayStats(s),entry={name:user.name,games:s.games};
 for(const k of Object.keys(metrics)){
  if(k==='rate'&&stats.games<limits.rate||k==='avg'&&stats.ab<limits.avg)continue;
  entry[k]=-stats[k];
 }
 return entry;
}
export function appendRank(state,pid,v,metric,self){
 const value=-v[metric];
 state.n++;
 if(value!==state.previous)state.rank=state.n;
 state.previous=value;
 if(pid===self)state.mine=state.rank;
 return {rank:state.rank,name:v.name,games:v.games,value,self:pid===self};
}
const pause=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const outstanding=new Map();
export function storeFor(fb){
 const {dbSdk:d,db,uid}=fb;
 const ref=k=>d.ref(db,'spark1/'+k);
 const get=async k=>(await d.get(ref(k))).val();
 const patch=changes=>d.update(ref(''),changes);
 const user='users/'+uid,stats='totals/'+uid,used='used/'+uid;
 const readProfile=async()=>await get(user);
 async function save(q){
  const current=await readProfile();
  check(q.op==='register'?!current:!!current);
  const pid=current?.pid||hex(crypto.getRandomValues(new Uint8Array(16)));
  const p=profile(q.name,q.home,q.listed,pid);
  const changes={[user]:p,['names/'+pid]:p.name};
  if(!current)changes['owners/'+pid]=uid;
  else changes['board/'+pid]=listing(p,await get(stats));
  await patch(changes);
 }
 async function remove(){
  const {pid}=await readProfile();
  // Keep only a false tombstone. A public player key must never be claimed again.
  const changes=Object.fromEntries([user,stats,used,'names/'+pid,'board/'+pid,'modes/'+uid,'rivals/'+uid,'pending/'+uid].map(k=>[k,null]));
  changes['owners/'+pid]=false;
  await patch(changes);
  await fb.authSdk.deleteUser(fb.auth.currentUser);
 }
 async function rankings(metric,page){
  check(Object.hasOwn(metrics,metric)&&Number.isInteger(page)&&page>=0);
  const p=await readProfile(),self=p?.listed?p.pid:null;
  const own=self?await get('board/'+self):null;
  const state={n:0,mine:null},rows=[];
  let cursor=null,more=false;
  // Read bounded pages. Stop as soon as the display and personal rank are known.
  do{
   const constraints=[d.orderByChild(metric),cursor?d.startAfter(cursor.value,cursor.key):d.startAt(-Number.MAX_SAFE_INTEGER),d.limitToFirst(20)];
   const snap=await d.get(d.query(ref('board'),...constraints));
   let count=0;
   snap.forEach(child=>{
    const v=child.val();
    cursor={value:v[metric],key:child.key};count++;
    const row=appendRank(state,child.key,v,metric,self);
    if(state.n>page*20&&state.n<=page*20+20)rows.push(row);
    if(state.n>page*20+20)more=true;
   });
   if(count<20||more&&(own?.[metric]==null||state.mine))break;
  }while(cursor);
  return {rows,more,mine:state.mine};
 }
 async function opponents(cursor){
  const args=[d.orderByKey(),d.limitToFirst(21)];
  if(cursor)args.push(d.startAfter(cursor));
  const snap=await d.get(d.query(ref('rivals/'+uid),...args));
  const ids=[];
  snap.forEach(item=>{ids.push(item.key)});
  const rivals=await Promise.all(ids.slice(0,20).map(async pid=>{
   const name=await get('names/'+pid);
   return {name:name||'削除済み',...displayStats(snap.child(pid).val())};
  }));
  return {rivals,next:ids.length>20?ids[19]:null};
 }
 async function details(){
  const [all,modes,page]=await Promise.all([get(stats),get('modes/'+uid),opponents()]);
  return {stats:displayStats(all||{}),modes:modes||{},...page};
 }
 async function join(room,role,side){
  const p=await readProfile();
  if(!p)return false;
  const path='games/'+room+'/'+role;
  await patch({[path]:{pid:p.pid,side,at:d.serverTimestamp()}});
  return true;
 }
 async function applyConfirmed(room,p,game){
  const r=game.result;
  check(r&&game.agree===r.hash&&game.host.side!==game.guest.side);
  const [mine,rival]=game.host.pid===p.pid?[game.host,game.guest]:[game.guest,game.host];
  check(mine.pid===p.pid&&mine.pid!==rival.pid);
  const [a,b]=mine.side===0?[r.a,r.b]:[r.b,r.a];
  const marker=used+'/'+room,mode='modes/'+uid+'/'+r.mode,opp='rivals/'+uid+'/'+rival.pid;
  for(let pass=0;pass<3;pass++){
   if(await get(marker))return;
   const [old,format,versus,account]=await Promise.all([get(stats),get(mode),get(opp),readProfile()]);
   check(account?.pid===p.pid);
   const total={...increment(old||{},a,b),last:room,at:game.confirmed};
   const changes={[stats]:total,[marker]:true,[mode]:{...increment(format||{},a,b),last:room},
    [opp]:{games:(versus?.games||0)+1,wins:(versus?.wins||0)+Number(a.runs>b.runs),last:room}};
   if(account.listed)changes['board/'+p.pid]=listing(account,total);
   try{await patch(changes);return}catch(e){if(pass===2&&!await get(marker))throw e}
  }
 }
 async function finish(room,result){
  const p=await readProfile();
  if(!p)return {status:'excluded'};
  const path='games/'+room;
  let game=await get(path);
  if(!game?.host||!game.guest)return {status:'excluded'};
  const record=await proposal(result,p.pid);
  await d.set(ref('pending/'+uid),room);
  if(!game.result){
   // First writer wins. Both participants may arrive simultaneously.
   try{await d.set(ref(path+'/result'),record)}catch(e){
    if(!(await get(path+'/result')))throw e;
   }
   game=await get(path);
  }
  const r=game.result;
  if(!r||r.hash!==record.hash||r.mode!==record.mode||
    ![r.a,r.b].every((v,i)=>Object.entries(i?record.b:record.a).every(([k,n])=>v[k]===n)))return {status:'conflict'};
  if(r.author!==p.pid&&!game.agree){
   try{await patch({[path+'/agree']:record.hash,[path+'/confirmed']:d.serverTimestamp()})}
   catch(e){if(await get(path+'/agree')!==record.hash)throw e}
  }
  for(const delay of [0,350,850,1800,3500,6000]){
   if(delay)await pause(delay);
   game=await get(path);
   if(game?.agree){
    await applyConfirmed(room,p,game);
    await clearPending(room);
    return {status:'saved'};
   }
  }
  return {status:'waiting'};
 }
 async function clearPending(room){
  // Seed transaction cache first. Do not erase a newer game from another tab.
  if(await get('pending/'+uid)===room)
   await d.runTransaction(ref('pending/'+uid),current=>current===null||current===room?null:undefined);
 }
 async function recover(p){
  const room=await get('pending/'+uid);
  if(!room)return;
  const game=await get('games/'+room);
  if(game?.agree){await applyConfirmed(room,p,game);await clearPending(room)}
 }
 return async q=>{
  check(fb.auth.currentUser?.uid===uid);
  switch(q.op){
   case 'me':{
    const p=await readProfile();
    if(p)await recover(p);
    return p?{registered:true,...p}:{registered:false};
   }
   case 'register':case 'edit':return save(q);
   case 'delete':return remove();
   case 'ranking':return rankings(q.metric,q.page);
   case 'details':return details();
   case 'opponents':return opponents(q.cursor);
   case 'join':return {eligible:await join(q.room,q.role,q.side)};
   case 'finish':{
    const key=uid+':'+q.room;
    if(!outstanding.has(key))outstanding.set(key,finish(q.room,q.result).finally(()=>outstanding.delete(key)));
    return outstanding.get(key);
   }
   default:throw Error();
  }
 };
}
