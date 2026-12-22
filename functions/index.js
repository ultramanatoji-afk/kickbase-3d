import {onRequest} from 'firebase-functions/v2/https';
import {initializeApp} from 'firebase-admin/app';
import {getAuth} from 'firebase-admin/auth';
import {getDatabase} from 'firebase-admin/database';
import {apply,check,digest,randomId} from './records.js';
initializeApp({databaseURL:process.env.FUNCTIONS_EMULATOR?'https://demo-kickbase-default-rtdb.firebaseio.com':'https://kickbase-ds-tower-default-rtdb.asia-southeast1.firebasedatabase.app'});
const db=getDatabase();
const root=db.ref('recordsV1');
async function limit(key,now,max){
 const ref=db.ref('recordLimits/'+digest(key));
 const result=await ref.transaction(v=>{
  if(!v||v.until<=now)return {until:now+600000,n:1};
  if(v.n>=max)return;
  return {until:v.until,n:v.n+1};
 });
 check(result.committed);
}
export const playerRecords=onRequest({region:'asia-southeast1',minInstances:0,maxInstances:2,
 cors:process.env.FUNCTIONS_EMULATOR?true:['https://ultramanatoji-afk.github.io','https://kickbase-v4-lab.energeticgoldfinch256.chatgpt.site']},async(req,res)=>{
 res.set('Cache-Control','no-store');
 try{
  check(req.method==='POST'&&req.is('application/json')&&req.rawBody.length<=65536);
  const {uid,firebase}=await getAuth().verifyIdToken((req.get('authorization')||'').replace(/^Bearer /,''),true);
  check(firebase.sign_in_provider==='anonymous');
  const q=req.body,now=Date.now(),ctx={uid,now,nonce:randomId()};
  await limit('user:'+uid,now,120);
  if(q.op==='issue'||q.op==='redeem'){
   await limit('code:'+uid,now,6);
   await limit('network:'+req.ip,now,25);
  }
  if(q.op==='join'){
   check(typeof q.room==='string'&&/^4a42[a-f0-9]{28}$/.test(q.room));
   const ref=db.ref('kickbaseRooms268/'+q.room);
   ctx.room=Object.fromEntries(await Promise.all(['host','guest','createdAt'].map(async k=>[k,(await ref.child(k).once('value')).val()])));
  }
  const snapshot=await root.once('value');
  if(['me','ranking'].includes(q.op)){
   res.json(apply(snapshot.val()||{},ctx,q));return;
  }
  let reply;
  const result=await root.transaction(current=>{
   const data=current||{};
   reply=apply(data,ctx,q);
   return data;
  });
  check(result.committed);
  if(q.op==='delete')await getAuth().deleteUser(uid);
  res.json(reply);
 }catch{
  res.status(400).json({error:'受付できません。入力内容・有効期限・試行回数をご確認ください。'});
 }
});
