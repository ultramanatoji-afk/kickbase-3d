import {test} from 'node:test';
import assert from 'node:assert/strict';
import {summary,advance,counts,validate} from '../spark.mjs';
const a={at:10,runs:3,against:0,ab:7,hits:3,hr:1,so:6};
test('ties retain first date, loss cannot set winning margin, no AB gives no average',()=>{
 const x=advance(null,a),y=advance(x,{...a,at:20});
 assert.equal(y.avg.at,10);assert.equal(y.so.at,10);
 assert.equal(y.best,2);
 const loss=advance(null,{...a,runs:0,against:7,hits:0,hr:0,ab:0});
 assert.equal(loss.margin,undefined);assert.equal(loss.avg,undefined);
 assert.equal(advance(y,{...a,against:4}).streak,0);
 assert.equal(advance(x,{...a,hits:429,ab:1000,at:30}).avg.at,30);
});
test('weighted combined rate and peaks by original format, no invented streak',()=>{
 const c={net3:counts({games:9,wins:3,hits:99}),cpu3:advance(null,a),cpu5:advance(null,{...a,runs:10})};
 const s=summary(c,'all',3);
 assert.equal(s.rate,.4);assert.equal(s.best,undefined);assert.equal(s.records.runs.v,3);
 assert.equal(summary(c,'all').records.runs.v,10);
 assert.deepEqual(summary(c,'net',3).records,{});
 assert.deepEqual(counts(c.net3),c.net3);
});
for(const innings of [3,5,7])test('reject abandoned '+innings+' innings, accept skipped bottom',()=>{
 const rows=[0,1].map(()=>Array.from({length:innings},()=>[0,3,0,0,0,0,3,0]));
 rows[1][0]=[1,4,1,0,1,0,3,0];rows[1][innings-1]='X';
 const game={rows,innings,score:[0,1],hits:[0,1],over:false};
 assert.throws(()=>validate(game));
 assert.equal(validate({...game,over:true})[1].hr,1);
 rows[0].pop();rows[1].pop();assert.throws(()=>validate({...game,over:true}));
});
