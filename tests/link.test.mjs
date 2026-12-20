import {test} from 'node:test';
import assert from 'node:assert/strict';
import {Link,Clock} from '../engine.mjs';

for(const [rtt,jitter=0,loss=0,outage=0,duplicate=0,stall=0] of [
 [0],[50],[100],[300],[500],[1000],[100,40],[300,200],
 [100,0,.05],[100,0,.2],[100,0,0,0,.5],[100,0,0,500],
 [100,0,0,3000],[100,0,0,0,0,800],[500,220,.15,1500,.3,400],[1000,400,.25,3000,.5,1000]
]){
 test(`RTT ${rtt} jitter ±${jitter} loss ${loss} outage ${outage} duplicate ${duplicate} stall ${stall}`,()=>{
  let seed=20261220;
  function random(){seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/2**32}
  const peers=[new Link('game'),new Link('game')],wire=[],applied=[];
  let recovery,peak=0;
  for(let t=0;t<60000;t+=10){
   if(t<6000&&t%100===0)peers[0].emit(Math.floor(t/1000),t,'event',t);
   for(const [i,l] of peers.entries()){
    if(i&&t>=1600&&t<1600+stall)continue;
    const packet=l.packet(t);
    peak=Math.max(peak,l.queue.length);
    if(packet&&random()>=loss&&(t<1000||t>=1000+outage)){
     const at=t+Math.max(0,rtt/2+jitter*(2*random()-1));
     wire.push({at,to:1-i,packet});
     if(random()<duplicate)wire.push({at:at+50,to:1-i,packet});
    }
    for(let j=wire.length-1;j>=0;j--){
     if(wire[j].to!==i||wire[j].at>t)continue;
     l.receive(wire.splice(j,1)[0].packet,t);
    }
    for(const e of l.inbox.splice(0)){
     applied.push(e.data);
     if(e.data>=1000+outage)recovery??=t-1000-outage;
    }
   }
   if(t>6000&&!peers[0].queue.length)break;
  }
  assert.deepEqual(applied,Array.from({length:60},(_,i)=>i*100));
  assert.equal(peers[0].queue.length,0);
  console.log({rtt,jitter,loss,outage,peak,recovery,duplicates:peers[1].stats.duplicates,gaps:peers[1].stats.gaps});
 });
}
test('different rendering rates and suspended frame',()=>{
 for(const fps of [24,30,60,90,120,144]){
  let ticks=0;
  const c=new Clock();
  for(let i=0;i<fps*10;i++)c.step(1000/fps,()=>ticks++);
  assert.equal(ticks,600);
  assert.equal(c.step(800,()=>ticks++),false);
  assert.equal(ticks,600);
 }
});
test('bounded queue and room isolation',()=>{
 const a=new Link('a'),b=new Link('b');
 for(let i=0;i<128;i++)a.emit(1,i,'input',i);
 assert.throws(()=>a.emit(1,129,'input',1));
 b.receive(a.packet(0),10);
 assert.equal(b.inbox.length,0);
});
test('four timestamps remove peer processing delay',()=>{
 const a=new Link('room'),b=new Link('room');
 a.emit(1,2,'kick',[]);
 b.receive(a.packet(100),650);
 a.receive(b.packet(730),280);
 assert.equal(a.stats.rtt,100);
 assert.equal(a.stats.offset,500);
 assert.equal(a.queue.length,0);
});
