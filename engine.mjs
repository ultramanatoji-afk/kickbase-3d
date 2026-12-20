// All gameplay packets use the same sequence space across RTC and RTDB.
// RTDB can overwrite an outstanding write: retry from the oldest unacked ID.
export const STEP=1000/60;
export class Link {
 constructor(room,now=0){
  this.room=room;
  this.queue=[];
  this.inbox=[];
  this.pending=new Map();
  this.id=this.rx=this.serial=this.remote=0;
  this.lastRx=now;
  this.lastTx=this.retry=-Infinity;
  this.stats={rtt:0,jitter:0,offset:0,duplicates:0,gaps:0,retries:0,tx:0,rx:0,switches:0,stalls:0,corrections:0};
 }
 emit(play,tick,kind,data){
  if(this.queue.length>=128)throw Error('送信待ちが上限に達しました');
  this.queue.push({id:++this.id,play,tick,kind,data:structuredClone(data)});
 }
 packet(now){
  const fresh=this.queue.some(e=>!e.sent);
  const retry=now-this.retry>=Math.max(220,Math.min(1500,this.stats.rtt*1.25));
  if(!fresh&&!this.dirty&&now-this.lastTx<1000&&!(retry&&this.queue.length))return;
  const events=[];
  for(const e of this.queue){
   if(e.sent&&!retry)continue;
   if(e.sent)this.stats.retries++;
   const {sent,...body}=e;
   events.push(body);
   e.sent=true;
   if(events.length===4)break;
  }
  if(retry&&events.length)this.retry=now;
  this.lastTx=now;
  this.dirty=false;
  return {type:'v4',room:this.room,n:++this.serial,time:now,echo:this.echo,ack:this.rx,events};
 }
 receive(d,now){
  if(d.room!==this.room||!Number.isSafeInteger(d.n)||!Number.isFinite(d.time)||!Array.isArray(d.events)||d.events.length>4)return;
  this.lastRx=now;
  if(d.n>this.remote){
   this.remote=d.n;
   this.echo=[d.time,now];
   if(Number.isSafeInteger(d.ack)&&d.ack<=this.id)this.queue=this.queue.filter(e=>e.id>d.ack);
   if(Array.isArray(d.echo)){
    const [a,b]=d.echo,rtt=now-a-(d.time-b),s=this.stats;
    if(rtt>=0&&rtt<5000&&a<=now&&b<=d.time){
     s.jitter=.8*s.jitter+.2*Math.abs(rtt-(s.rtt||rtt));
     s.rtt=.8*(s.rtt||rtt)+.2*rtt;
     s.offset=((b-a)+(d.time-now))/2;
    }
   }
  }
  for(const e of d.events){
   this.dirty=true;
   if(!Number.isSafeInteger(e.id)||!Number.isSafeInteger(e.tick)||e.tick<0||!Number.isSafeInteger(e.play))continue;
   if(e.id<=this.rx){this.stats.duplicates++;continue}
   if(e.id>this.rx+128)continue;
   if(e.id!==this.rx+1)this.stats.gaps++;
   this.pending.set(e.id,e);
   while(this.pending.has(this.rx+1)){
   if(this.inbox.length>=128)throw Error('受信待ちが上限に達しました');
   this.rx++;
   this.inbox.push(this.pending.get(this.rx));
    this.pending.delete(this.rx);
   }
  }
 }
}
export class Clock {
 rest=0;
 step(ms,fn){
  if(ms>250){this.rest=0;return false}
  this.rest+=Math.max(0,ms);
  while(this.rest+1e-9>=STEP){this.rest-=STEP;fn()}
  return true;
 }
}
