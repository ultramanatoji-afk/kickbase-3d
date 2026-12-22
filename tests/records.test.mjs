import "../profile.mjs";
import {test} from 'node:test';
import assert from 'node:assert/strict';
import {validate,increment,displayStats,profile,proposal,listing,metrics,appendRank} from '../spark.mjs';
const home={tower:'A',floor:24,room:'A3'};
const pid='a'.repeat(32);
const result=(n=3,extra=0,skip=false)=>{
 const blank=()=>[0,3,0,0,0,0,3,0];
 const rows=[Array.from({length:n+extra},blank),Array.from({length:n+extra},blank)];
 if(skip){rows[1][0]=[1,4,1,0,1,0,3,0];rows[1][n-1]='X'}
 else rows[1][n+extra-1]=[1,1,1,0,1,0,0,0];
 return {rows,score:[0,1],hits:[0,1],over:true,innings:n};
};
test('name validation, private housing and constrained ranges',()=>{
 for(const name of ['  ','','a'.repeat(17),'　','a\nb'])assert.throws(()=>profile(name,home,true,pid));
 for(const [tower,floor,room] of [['A',7,'A1'],['B',28,'B2'],['A',39,'A2'],['B',8,'A3'],['none',8,'A1'],['A',12,'A4']])
  assert.throws(()=>profile('七',{tower,floor,room},true,pid));
 for(const [tower,floor,room] of [['A',8,'A1'],['A',38,'A2'],['B',8,'B2'],['B',27,'B3']])
  assert.equal(profile('ABC',{tower,floor,room},true,pid).home.floor,floor);
 const p=profile('七',home,true,pid);
 assert.notEqual(p.pid,profile('七',home,true,'b'.repeat(32)).pid);
 assert.equal(profile('No tower',{tower:'none'},false,pid).home.tower,'none');
});
for(const n of [3,5,7])test(n+' innings, walkoff, extras, skipped bottom and invalid results',()=>{
 for(const r of [result(n),result(n,2),result(n,0,true)])assert.equal(validate(r)[1].hr,1);
 for(const patch of [{score:[0,9]},{hits:[-1,1]},{over:false},{innings:4}])assert.throws(()=>validate({...result(n),...patch}));
 const bad=result(n);bad.rows[0][0][5]=50;assert.throws(()=>validate(bad));
});
test('distinct authors, identical games, changed outcomes',async()=>{
 const a=await proposal(result(),pid),b=await proposal(result(),'b'.repeat(32));
 assert.notEqual(a.author,b.author);assert.equal(a.hash,b.hash);
 assert.notEqual(a.hash,(await proposal(result(5),pid)).hash);
});
test('career totals, qualification, leaderboard privacy, opt out',()=>{
 const p=profile('七',home,true,pid);
 const [lost,won]=validate(result());
 let s={};
 for(let i=1;i<=5;i++){
  s=increment(s,won,lost);
  const card=listing(p,s);
  if(i<5)assert.equal(card.rate,undefined);
  if(i<3)assert.equal(card.avg,undefined);
  assert.ok(!JSON.stringify(card).includes(pid)&&!JSON.stringify(card).includes('A3'));
 }
 assert.equal(listing(p,s).rate,-1);
 assert.equal(listing(p,s).avg,-1/7);
 assert.equal(listing({...p,listed:false},s),null);
 assert.equal(listing({...p,name:'変更'},s).name,'変更');
 assert.equal(listing(p,{...s,pa:19}).avg,undefined);
 assert.equal(listing(p,{...s,pa:20}).avg,-.25);
 assert.equal(s.best,5);assert.equal(s.rbi,5);assert.equal(s.so,45);
 s=displayStats(increment(s,lost,won));
 assert.deepEqual([s.games,s.streak,s.best,s.losses,s.rate],[6,0,5,1,5/6]);
});
test('competition rank survives page boundary on every metric',()=>{
 for(const k of Object.keys(metrics)){
  const state={n:0};
  const rows=Array.from({length:22},(_,i)=>appendRank(state,i,{name:'七',games:5,[k]:-Math.floor((21-i)/3)},k,21));
  assert.deepEqual(rows.slice(-4).map(r=>r.rank),[17,20,20,20]);assert.equal(state.mine,20);
 }
});
