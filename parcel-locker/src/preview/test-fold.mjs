import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const {poseBlank,foldSeconds}=await import('data:text/javascript;base64,'+readFileSync(new URL('./folding.js',import.meta.url)).toString('base64'));
const net=JSON.parse(readFileSync(process.argv[2]||new URL('../model.json',import.meta.url),'utf8')).blank;
const close=(v,w)=>assert(Math.abs(v-w)<1e-6,[v,w].join(' vs '));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
let closest=Infinity;
for(let step=0;step<=foldSeconds*60;step++){
 const time=step/60,pose=poseBlank(net,time);
 const component=id=>pose.parts.find(p=>p.name===id);
 const eq=(a,b)=>a.forEach((v,i)=>close(v,b[i]));
 for(const m of pose.parts){
   for(const r of [m.u,m.v,m.n])close(dot(r,r),1);
   close(dot(m.u,m.v),0);
   if(m.name!=='tape')close(m.th,3);
 }
 const {knee,knuckle,tab:[l,r]}=net;
 for(const x of [l,r]){
   eq(component('base2').xyz([x,knee]),component('neck').xyz([x,0]));
   eq(component('neck').xyz([x,knuckle-knee]),component('tip').xyz([x,0]));
 }
 if(time===0){
   const flat=pose.parts.flatMap(m=>m.outline.map(q=>m.xyz(q)));
   const extent=i=>Math.max(...flat.map(p=>p[i]))-Math.min(...flat.map(p=>p[i]));
   eq([extent(0),extent(1),extent(2)],[1123,0,493]);
 }
 if(time>=11.7&&time<=17.6){
   for(const name of ['neck','tip']){
    const m=component(name);
    for(const p of m.outline)for(const z of [-1.5,1.5]){
     const [x,y]=m.xyz(p,z);
     closest=Math.min(closest,y-120);
     assert(y>120 && x>=105.5-1e-6 && x<=191.5+1e-6);
    }
   }
 }
 if(time>=17.6){
   const m=component('tip');
   for(const q of m.outline)for(const dz of [-1.5,1.5])
     assert(m.xyz(q,dz)[2]>=net.floor_z[0]+net.t/2+1-1e-6);
 }
 if(time>=11.7){
   for(const m of [component('neck'),component('tip')]){
     for(let j=0;j<=100;j++)for(const dz of [-1.5,1.5]){
       const [x,,z]=m.xyz([l,j*(m.name==='neck'?10:30)/100],dz);
       if(z>=1.5&&z<=4.5)assert(x>=105.5-1e-6 && x<=191.5+1e-6,'interference with side flap');
     }
   }
 }
 if(time===foldSeconds){
   const m=component('tip');
   close(120-Math.min(...m.outline.map(q=>m.xyz(q)[1])),36);
   close(m.xyz(m.outline[0])[2]-net.t-net.floor_z[0],1);
   for(const i of [0,1,2,3]){
     const n=component('lid'+i);
     for(const v of n.outline)close(n.xyz(v)[2],net.h-(i%2)*net.t);
   }
 }
}
console.log('1561 fold poses. Minimum tongue clearance to the notch edge during insertion:',closest.toFixed(2),'mm');
