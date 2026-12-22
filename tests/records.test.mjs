import "../profile.mjs";
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {apply,validate,randomId} from '../functions/records.js';
const home={tower:'A',floor:24,room:'A3'};
const reg={op:'register',name:'七',home};
const now=Date.now();
const dbFor=()=>{
 const db={};
 const call=(uid,q,time=now)=>apply(db,{uid,nonce:randomId(),room:{host:'a',guest:'b',createdAt:now},now:time},q);
 return {db,call};
};
const result=(n=3,extra=0,skip=false)=>{
 const blank=()=>[0,3,0,0,0,0,3,0];
 const rows=[Array.from({length:n+extra},blank),Array.from({length:n+extra},blank)];
 if(skip){rows[1][0]=[1,4,1,0,1,0,3,0];rows[1][n-1]='X'}
 else rows[1][n+extra-1]=[1,1,1,0,1,0,0,0];
 return {rows,score:[0,1],hits:[0,1],over:true,innings:n};
};
function start(call,num){
 const room='4a42'+String(num).padStart(28,'0');
 for(const [side,u] of ['a','b'].entries())assert.equal(call(u,{op:'join',room,side}).eligible,true);
 return {op:'finish',room,result:result()};
}
test('name, private home and exact tower ranges',()=>{
 const {call}=dbFor();
 for(const name of ['  ','','a'.repeat(17)])assert.throws(()=>call('a',{...reg,name}));
 for(const [tower,floor,room] of [['A',7,'A1'],['B',28,'B2'],['A',39,'A2'],['B',8,'A3'],['none',8,'A1'],['A',12,'A4']])
  assert.throws(()=>call('a',{...reg,home:{tower,floor,room}}));
 for(const [tower,floor,room] of [['A',8,'A1'],['A',38,'A2'],['B',8,'B2'],['B',27,'B3']])
  call(tower+floor,{...reg,home:{tower,floor,room}});
 call('a',reg);call('b',reg);call('c',{...reg,home:{tower:'none'}});
 assert.equal(call('b',{op:'me',uid:'a'}).name,reg.name);
 assert.throws(()=>call('c',{op:'admin'}));
});
test('one-time transfer, expiry, replacement and old device',()=>{
 const {db,call}=dbFor();call('a',reg);
 const issue=()=>call('a',{op:'issue'}).code;
 const first=issue(),code=issue();
 assert.ok(!JSON.stringify(db).includes(code));
 const redeem={op:'redeem',code};
 assert.throws(()=>call('new',{...redeem,code:first}));
 assert.throws(()=>call('new',redeem,now+900000));
 call('new',redeem);
 assert.throws(()=>call('other',redeem));
 assert.equal(call('a',{op:'me'}).registered,false);
 assert.equal(call('new',{op:'me'}).name,'七');
});
for(const n of [3,5,7])test(n+' innings, walkoff, extras, skipped bottom and invalid results',()=>{
 for(const r of [result(n),result(n,2),result(n,0,true)])assert.equal(validate(r)[1].hr,1);
 for(const patch of [{score:[0,9]},{hits:[-1,1]},{over:false},{innings:4}])assert.throws(()=>validate({...result(n),...patch}));
 const bad=result(n);bad.rows[0][0][5]=50;assert.throws(()=>validate(bad));
});
test('two participants, conflicts, replay, eligibility, ties, rename and delete',()=>{
 const {db,call}=dbFor();call('a',reg);
 assert.equal(call('a',{op:'join',room:'4a42'+'1'.repeat(28),side:0}).eligible,false);
 call('b',reg);
 const q=start(call,0);
 assert.throws(()=>call('a',{...q,room:'4a42'+'f'.repeat(28)}));
 call('a',q);call('a',q);
 assert.deepEqual(call('a',{op:'me'}).stats,{});
 assert.equal(call('b',{...q,result:result(5)}).status,'conflict');
 assert.throws(()=>call('b',q));
 const rank=metric=>call('b',{op:'ranking',metric});
 for(let i=1;i<=5;i++){
  const match=start(call,i);
  match.result.rows[0][2][6]=0; // Both teams finish with six strikeouts.
  call('b',match);call('a',match);call('a',match);
  if(i===1)assert.equal(rank('avg').rows.length,0);
  if(i===4)assert.equal(rank('rate').rows.length,0);
 }
 call('b',{op:'rename',name:'<img>'});
 for(const key of ['wins','hits','hr','rbi','rate','avg','best','so']){
  const board=rank(key);assert.equal(board.rows.length,2);
  assert.ok(board.rows[0].value>=board.rows[1].value);
  assert.equal(board.mine,1);assert.ok(!JSON.stringify(board).includes('A3'));
 }
 assert.equal(rank('so').rows[1].rank,1);
 assert.equal(rank('wins').rows[0].name,'<img>');
 assert.equal(call('b',{op:'me'}).stats.games,5);
 assert.equal(call('a',{op:'me'}).rivals[0].losses,5);
 call('b',{op:'delete'});assert.equal(rank('wins').rows.length,1);
 assert.equal(call('a',{op:'me'}).rivals.length,0);
 call('a',{op:'delete'});assert.deepEqual(db.names,{});
});
