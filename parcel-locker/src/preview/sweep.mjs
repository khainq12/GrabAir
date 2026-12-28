// Swept boxes for the CAD viewer. Run after cad.py, or pass an exported model.json.
import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const {track,coordinates}=await import('data:text/javascript;base64,'+readFileSync(new URL('./motion.js',import.meta.url)).toString('base64'));
const model=JSON.parse(readFileSync(process.argv[2]||new URL('../model.json',import.meta.url),'utf8'));
const axes=[0,1,2], eps=1e-6;
const reports=new Map(), all=model.items;
function dynamic(m,slot){
 return ['B','C','V','TL','TR','XL','XR','YF','YB','K','SK'].includes(m.g) || m.slot===slot;
}
const skids=[-1,1].flatMap(s=>[
 {id:'skid',g:'SK',p:[725+310*s-12.5,50,1530],d:[25,500,25]},
 ...[-165,165].map(y=>({id:'post',g:'SK',p:[725+310*s-8,300+y-8,1555],d:[16,16,166]}))
]);
function position(m,v,slot){
 if(m.g==='SK')return [m.p[0]+v.dx,m.p[1]+v.dy,m.p[2]+v.alt];
 return coordinates(m,v,slot)
}
// Each interval is a common smoothstep, so a single interpolation parameter
// describes relative translation exactly. Intersect the three open intervals.
function hit(a,b){
 let lo=0,hi=1,moving=false;
 for(let i=0;i<3;i++){
   const d=a.start[i]-b.start[i],vel=a.delta[i]-b.delta[i];
   const left=-a.m.d[i]+eps-d, right=b.m.d[i]-eps-d;
   if(Math.abs(vel)<eps){if(left>=0 || right<=0)return false;continue}
   moving=true;
   const p=left/vel,q=right/vel;
   lo=Math.max(lo,Math.min(p,q)); hi=Math.min(hi,Math.max(p,q));
   if(lo>=hi)return false;
 }
 return moving;
}
function throughRoof(a,b){
 if(a.m.id==='R01')[a,b]=[b,a];
 if(b.m.id!=='R01')return false;
 return model.parts.R01.windows.some(([x,y,w,h])=>[a.start,a.end].every(p=>
   p[0]>=x+b.start[0]-eps && p[0]+a.m.d[0]<=x+b.start[0]+w+eps &&
   p[1]>=y+b.start[1]-eps && p[1]+a.m.d[1]<=y+b.start[1]+h+eps));
}
function mating(a,b){
 const ids=[a.m.id,b.m.id].sort().join('/');
 if(ids==='Z07/Z10'){
   // The nut has a coaxial 16.2 mm hole around the 16 mm lead screw.
   if(a.m.id==='Z10')[a,b]=[b,a];
   assert.equal(a.m.d[0],16);
   for(const p of [b.start,b.end])for(const i of [0,1])
     assert.equal(p[i]+b.m.d[i]/2,a.start[i]+a.m.d[i]/2);
   assert(Math.min(b.start[2],b.end[2])>=a.start[2]);
   assert(Math.max(b.start[2],b.end[2])+b.m.d[2]<=a.start[2]+a.m.d[2]);
   return true;
 }
 if(ids==='X09/XP'){
   // Rack and pinion are pitch envelopes. This does not verify gear teeth.
   if(a.m.id==='XP')[a,b]=[b,a];
   assert.equal(a.m.d[1],b.m.d[1]);
   for(const k of ['start','end']){
     assert.equal(a[k][1],b[k][1]);
     assert.equal(b[k][2]+b.m.d[2]-a[k][2],2);
     assert(b[k][0]>=a[k][0] && b[k][0]+b.m.d[0]<=a[k][0]+a.m.d[0]);
   }
   return true;
 }
 return false;
}
function checkShelf(slot){
 const plate=all.find(m=>m.slot===slot), [px,py,z]=plate.p;
 const rails=all.filter(m=>m.id==='L07' && m.p[2]+m.d[2]===z && Math.abs(m.p[0]-px)<40)
   .sort((a,b)=>a.p[1]-b.p[1]);
 assert.equal(rails.length,2);
 const near=rails[0].p[1]+rails[0].d[1],far=rails[1].p[1];
 assert.equal(far-near,180);
 for(const rail of rails){
   assert(rail.p[0]<=px && rail.p[0]+rail.d[0]>=px+plate.d[0]);
   assert(rail.p[1]>=py && rail.p[1]+rail.d[1]<=py+plate.d[1]);
 }
 for(const id of ['X02','X03','X04']){
   const m=all.find(m=>m.id===id),gap=id==='X04'?18:16;
   assert.equal(m.p[1]-near,gap);
   assert.equal(far-(m.p[1]+m.d[1]),gap);
 }
}
for(const rack of all.filter(m=>m.id==='X09')){
 const bolts=all.filter(m=>m.host==='X05' && m.g===(rack.g==='C'?'B':'V'));
 assert.equal(bolts.length,4);
 for(const bolt of bolts)assert(bolt.p[1]-rack.p[1]-rack.d[1]>=1);
}
let intervals=0;
function check(slot,mode){
 const t=track(slot,mode);
 const otherParcels=all.filter(m=>m.slot && (mode==='center'||m.slot!==slot)).map(m=>({
   id:'stored-'+m.slot,g:'fixed',p:[m.p[0]+5,m.p[1]+5,m.p[2]+3],d:[300,250,200]
 }));
 const items=all.filter(m=>mode!=='center'||m.g!=='K').concat(skids,otherParcels);
 for(let s=0;s<t.intervals.length-1;s++){
   const begin=t.intervals[s],finish=t.intervals[s+1];
   const v=t.sample(begin),w=t.sample(finish);
   const path=items.map(m=>{
     const start=position(m,v,slot),end=position(m,w,slot);
     return {m,start,end,delta:axes.map(i=>end[i]-start[i])}
   });
   intervals++;
   const mobile=path.filter(a=>dynamic(a.m,slot)&&a.delta.some(n=>Math.abs(n)>eps));
   for (let a of mobile)for(let b of path){
     if(a===b||!hit(a,b)||throughRoof(a,b)||mating(a,b))continue;
     const info=m=>m.id+(m.host?'@'+m.host:'');
     const ids=[info(a.m),info(b.m)].sort().join(' / ');
     if (!reports.has(ids))reports.set(ids,[slot,mode,begin,finish,a.start,a.end,b.start,b.end]);
   }
 }
}
for(const slot of ['A1','A2','A3','B1','B2','B3']){
 checkShelf(slot);
 for(const mode of ['dispatch','receive'])check(slot,mode);
}
check('A2','center');
console.log(intervals,'intervals checked;',reports.size,'candidate pairs');
for(const [k,data] of reports)console.log(k,JSON.stringify(data));
assert.equal(reports.size,0,'Review unexpected interference between relatively moving parts');

