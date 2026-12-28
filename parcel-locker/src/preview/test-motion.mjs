import assert from 'node:assert/strict';
import {readFileSync} from 'node:fs';
const {track}=await import('data:text/javascript;base64,'+readFileSync(new URL('./motion.js',import.meta.url)).toString('base64'));
let count=0;
for (let mode of ['dispatch','receive','center'])for(let slot of ['A1','A2','A3','B1','B2','B3']){
 const t=track(slot,mode);
 for(let i=0;i<=t.duration*20;i++){
  const v=t.sample(i/20);
  assert(v.z>=312 && v.z<=1547 && Math.abs(v.x)<=450);
  const level=[0,1160,740,320][+slot[1]], side=slot[0]==='A'?-450:450;
  if(!v.align){
    const supported=v.px===side && v.pz===level;
    assert(supported || (v.pz===v.z && v.px===v.x));
    if(!v.carrying)assert(v.bx===v.px && v.by===0 && v.bz===v.pz+3);
    if(v.pz>1483)assert.equal(v.door,1);
    if(Math.abs(v.px)>0.001 && Math.abs(v.px)<450)assert.equal(v.pz,level+8);
  }
  assert(v.door>=0 && v.door<=1);
  if(Math.abs(v.x)>0.001)assert(Math.abs(v.z-[0,1160,740,320][+slot[1]])<=8.001);
  if(v.door>0)assert(v.cx===1 && v.cy===1);
  if(!v.align && v.bz+200>1486 && v.bz<1530)assert.equal(v.door,1);
  if(v.z>1486)assert.equal(v.door,1);
  count++;
 }
 const end=t.sample(t.duration);
 assert.equal(end.px,slot[0]==='A'?-450:450);
 assert.equal(end.pz,[0,1160,740,320][+slot[1]]);
 assert.equal(end.door+end.cx+end.cy+Math.abs(end.x),0);
 if(mode==='receive')assert.equal(end.bx,slot[0]==='A'?-450:450);
}
console.log(count,'poses checked');
