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
  if(i/20<(v.align?7:32)){
    assert(Math.abs(v.dx-Math.min(62,115*(1-v.cx)))<1e-6);
    assert(Math.abs(v.dy+Math.min(48,105*(1-v.cy)))<1e-6);
  }
  if(v.alt!==0)assert(v.cx===0 && v.cy===0);
  if(v.carrying)assert.equal(v.bz,1550+v.alt);
  if(!v.align){
    const clock=i/20;
    if(mode==='dispatch'&&clock<16){
      const dt=clock-7;
      if(dt<=0)assert.equal(v.x,0);
      else assert(v.alt===0 && v.cx===1 && v.cy===1);
      if(dt<=4)assert.equal(v.z,level-8);
      if(dt>=4&&dt<=6)assert.equal(v.x,side);
      if(dt>=6)assert.equal(v.z,level+8);
    }else{
    if(clock<=4 || clock>=41)assert.equal(v.z,level-8);
    if(clock>=4&&clock<=6||clock>=39&&clock<=41)assert.equal(v.x,side);
    if(clock>=6&&clock<=9||clock>=36&&clock<=39)assert.equal(v.z,level+8);
    if(clock>=9&&clock<=36)assert.equal(v.x,0);
    }
    if(clock===25)assert(v.bz===1550 && v.pz===1547 && v.z===1547);
  }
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
