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
export const career={games:'試合',wins:'勝利',losses:'敗戦',rate:'勝率',best:'最大連勝'};
export const peaks={runs:'最多得点',margin:'最大得点差',hits:'最多安打',hr:'最多本塁打',avg:'最高打率',so:'最多奪三振'};
export function counts(old={}){
 const {games=0,wins=0,best=0,streak=0}=old||{};
 return {games,wins,best,streak};
}
export function advance(old,event,all=false){
 const {runs,against,hits,hr,ab,so,at}=event;
 const win=runs>against;
 const n=counts(old);
 n.games++;n.wins+=+win;n.streak=win?n.streak+1:0;n.best=Math.max(n.best,n.streak);
 if(!all){
  for(const [key,value] of Object.entries({runs,margin:win?runs-against:null,hits,hr,avg:ab?hits/ab:null,so})){
   if(value!=null&&(!old?.[key]||value>old[key].v))n[key]={v:value,at};
   else if(old?.[key])n[key]=old[key];
  }
 }
 return n;
}
export function summary(cards,kind='all',mode='all'){
 const out={games:0,wins:0,records:{}};
 for(const type of kind==='all'?['cpu','net']:[kind]){
  const s=cards[type+mode]||{};
  out.games+=s.games||0;out.wins+=s.wins||0;
  if(kind!=='all')out.best=s.best||0;
  for(const m of mode==='all'?[3,5,7]:[mode]){
   for(const key of Object.keys(peaks)){
    const a=cards[type+m]?.[key],b=out.records[key];
    if(a&&(!b||a.v>b.v||a.v===b.v&&a.at<b.at))out.records[key]={...a,type,m};
   }
  }
 }
 out.losses=out.games-out.wins;out.rate=out.games?out.wins/out.games:0;
 return out;
}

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
  else {
   changes['board/'+pid]=careerListing(p,await get(stats));
   changes['directory/'+pid]=p.listed?p.name:null;
  }
  await patch(changes);
 }
 async function remove(){
  const {pid}=await readProfile();
  // Keep only a false tombstone. A public player key must never be claimed again.
  const changes=Object.fromEntries([user,stats,used,'names/'+pid,'board/'+pid,'modes/'+uid,'rivals/'+uid,'pending/'+uid].map(k=>[k,null]));
  changes['owners/'+pid]=false;
  for(const k of ['directory/'+pid,'cards/'+pid,'current/'+uid,'cpuUsed/'+uid])changes[k]=null;
  await patch(changes);
  await fb.authSdk.deleteUser(fb.auth.currentUser);
 }
 const cardsPath=p=>'cards/'+p.pid;
 async function cardsFor(p){
  const cards=await get(cardsPath(p))||{};
  if(!cards.netall){
   const [total,modes]=await Promise.all([get(stats),get('modes/'+uid)]);
   if(total)cards.netall=counts(total);
   for(const m of [3,5,7])if(modes?.[m])cards['net'+m]??=counts(modes[m]);
  }
  return cards;
 }
 async function migrate(p){
  const path=cardsPath(p);
  if(await get(path+'/netall'))return;
  const total=await get(stats);
  if(!total)return;
  const modes=await get('modes/'+uid);
  const updates={[path+'/netall']:counts(total)};
  for(const m of [3,5,7])if(modes?.[m])updates[path+'/net'+m]=counts(modes[m]);
  if(p.listed)updates['directory/'+p.pid]=p.name;
  await patch(updates);
 }
 async function addCards(changes,p,id,type,mode,a,b,at){
  const cards=await cardsFor(p);
  const event={id,type,mode:String(mode),rounds:Math.max(a.innings,b.innings),runs:a.runs,against:b.runs,hits:a.hits,hr:a.hr,ab:a.ab,so:b.k,at};
  changes['current/'+uid]=event;
  for(const suffix of ['all',mode]){
   const k=type+suffix;
   const path=cardsPath(p)+'/'+k;
   const next=advance(cards[k],event,suffix==='all');
   // advance reuses the exact object for ties and for lower scores.
   for(const [key,value] of Object.entries(next)){
    if(!Object.hasOwn(peaks,key)||value!==cards[k]?.[key])changes[path+'/'+key]=value;
   }
  }
  if(p.listed)changes['directory/'+p.pid]=p.name;
 }
 async function cpu(q){
  const {id,side,result,at}=q;
  check([0,1].includes(side)&&/^cpu[a-f0-9]{32}$/.test(id));
  const teams=validate(result),p=await readProfile();
  check(p&&p.pid===q.pid);
  const key='cpuUsed/'+uid+'/'+id;
  if(await get(key))return {status:'saved'};
  const changes={[key]:true};
  await addCards(changes,p,id,'cpu',result.innings,teams[side],teams[1-side],at);
  await patch(changes);
  return {status:'saved'};
 }
 async function leaders(){
  const p=await readProfile();
  const people=new Map();
  for(const source of ['directory','board']){
   let cursor;
   do{
    const q=[d.orderByKey(),d.limitToFirst(20)];
    if(cursor)q.push(d.startAfter(cursor));
    const snap=await d.get(d.query(ref(source),...q));
    let n=0;
    snap.forEach(child=>{
     const v=child.val(),id=child.key;
     cursor=id;n++;
     if(source==='directory')people.set(id,{name:v});
     else people.set(id,{...people.get(id),name:v.name,legacy:{games:v.games,wins:-v.wins,best:-v.best}});
    });
    if(n<20)break;
   }while(cursor);
  }
  const list=[...people],entries=[];
  for(let i=0;i<list.length;i+=12)await Promise.all(list.slice(i,i+12).map(async([id,{name,legacy}])=>{
   const cards=await get('cards/'+id)||{};
   if(legacy)cards.netall??=legacy;
   entries.push({name,cards,self:id===p?.pid,id});
  }));
  return entries;
 }
 async function standings({metric,page=0,kind='all',mode='all',snapshot}){
  const rows=[];
  for(const {name,cards,self,id} of snapshot||await leaders()){
   const s=summary(cards,kind,mode),record=s.records[metric],value=record?.v??s[metric];
   if(!s.games||value==null||metric==='rate'&&s.games<limits.rate)continue;
   rows.push({name,value,record,games:s.games,self,id});
  }
  rows.sort((a,b)=>b.value-a.value||a.id.localeCompare(b.id));
  rows.forEach((r,i)=>{delete r.id;r.rank=i&&rows[i-1].value===r.value?rows[i-1].rank:i+1});
  return {mine:rows.find(r=>r.self)?.rank,rows:rows.slice(page*20,page*20+20),more:rows.length>20*(page+1)};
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
 function careerListing(p,s){
  if(!p.listed||!s?.games)return null;
  return {games:s.games,name:p.name,wins:-s.wins,best:-s.best,...(s.games>=limits.rate?{rate:-s.wins/s.games}:{})};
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
   const total={...advance(old,{runs:a.runs,against:b.runs},true),last:room,at:game.confirmed};
   const changes={[marker]:true,
    [opp]:{games:(versus?.games||0)+1,wins:(versus?.wins||0)+Number(a.runs>b.runs),last:room}};
   const split={...advance(format,{runs:a.runs,against:b.runs},true),last:room};
   // Leave historical batting totals in place without resubmitting them.
   for(const [path,values] of [[stats,total],[mode,split]]){
    for(const [key,value] of Object.entries(values))changes[path+'/'+key]=value;
   }
   if(account.listed)changes['board/'+p.pid]=careerListing(account,total);
   await addCards(changes,account,room,'net',r.mode,a,b,game.confirmed);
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
    if(p){await migrate(p);await recover(p)}
    return p?{registered:true,...p}:{registered:false};
   }
   case 'register':case 'edit':return save(q);
   case 'delete':return remove();
   case 'leaders':return leaders();
   case 'ranking':return standings({...q,kind:q.kind||'net'});
   case 'cards':return cardsFor(await readProfile());
   case 'cpu':return cpu(q);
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
