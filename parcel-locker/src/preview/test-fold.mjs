import {readFileSync} from 'node:fs';
import assert from 'node:assert/strict';
const {poseBlank,foldSeconds}=await import('data:text/javascript;base64,'+readFileSync(new URL('./folding.js',import.meta.url)).toString('base64'));
const net=JSON.parse(readFileSync(process.argv[2]||new URL('../model.json',import.meta.url),'utf8')).blank;
const close=(v,w)=>assert(Math.abs(v-w)<1e-6,[v,w].join(' vs '));
const dot=(a,b)=>a.reduce((s,v,i)=>s+v*b[i],0);
// Extruded triangles detect collisions outside the connected fold lines.
// Each pair checked here consists of disjoint panels in the developed blank.
import {ShapeUtils,Vector2,Vector3} from 'three';
const vec=p=>new Vector3(...p),minus=(p,q)=>p.clone().sub(q),cross=(p,q)=>p.clone().cross(q)
const bounds=(points,axis)=>{const ds=points.map(p=>p.dot(axis));return [Math.min(...ds),Math.max(...ds)]}
function prism(m,tri){
 const n=vec(m.n),ps=tri.map(k=>vec(m.xyz(m.outline[k])))
 const edges=ps.map((p,i)=>minus(p,ps[(i+1)%3]).normalize())
 const vs=[-1,1].flatMap(sign=>ps.map(p=>p.clone().addScaledVector(n,sign*m.th/2)))
 return {axes:[n,...edges.map(p=>cross(n,p))],dirs:[n,...edges],vs}
}
const axes=[[1,0,0],[0,1,0],[0,0,1]].map(vec)
function clearance(a,b){
 let depth=1e9
 for(const axis of [...a.axes,...b.axes,...a.dirs.flatMap(d=>b.dirs.map(q=>cross(d,q)))]){
   if(axis.lengthSq()<1e-12)continue
   axis.normalize()
   const [l,r]=bounds(a.vs,axis),[L,R]=bounds(b.vs,axis)
   depth=Math.min(depth,r-L,R-l)
   if(depth<=1e-5)return 0
 }
 return depth
}
const seams=new Set(['wall0-joint','joint-tab','wall3-joint','wall0-wall3',
 'wall0-wall1','wall1-wall2','wall2-wall3','base2-neck','neck-tip',
 ...[0,1,2,3].flatMap(i=>['wall'+i+'-base'+i,'wall'+i+'-lid'+i])]);
const triangles=new Map();
function checkContact(parts,time){
 const objects=parts.map(m=>{
   // Each wall's full outer polygon is conservative at the two hook holes.
   if(!triangles.has(m.name))triangles.set(m.name,
     ShapeUtils.triangulateShape(m.outline.map(p=>new Vector2(...p)),[]));
   const tris=triangles.get(m.name).map(tri=>prism(m,tri));
   const ps=tris.flatMap(t=>t.vs);
   return {name:m.name,tris,b:axes.map(a=>bounds(ps,a))};
 });
 for(const [idx,a] of objects.entries())for(const b of objects.slice(idx+1)){
   if(a.b.some(([l,r],j)=>r<=b.b[j][0]+1e-5||l>=b.b[j][1]-1e-5))continue;
   const pair=a.name+'-'+b.name;
   if(seams.has(pair)||seams.has(b.name+'-'+a.name))continue;
   for(const x of a.tris)for(const y of b.tris)assert(clearance(x,y)<1e-5,pair+' at '+time);
 }
}
let closest=Infinity,prior=[];
for(let step=0;step<=foldSeconds*60;step++){
 const time=step/60,pose=poseBlank(net,time);
 checkContact(pose.parts,time);
 const {bends,glue,fold,first,last,caps,tape}=pose;
 const angles=[glue,...bends.slice(1),fold[0],fold[3],fold[1],first,fold[2],last,
               caps[1],caps[3],caps[0],caps[2],tape];
 if(prior.length)assert(angles.filter((v,i)=>Math.abs(v-prior[i])>1e-7).length<=1,'concurrent fold at '+time);
 prior=angles;
 const right=Math.PI/2;
 if(fold[0])assert(bends.slice(1).every(k=>k===1)&&glue===1);
 if(fold[3])close(fold[0],right);
 if(fold[1])close(fold[3],right);
 if(first)close(fold[1],right);
 if(fold[2]&&fold[2]<right)close(first,105*Math.PI/180);
 if(last){close(first,right);close(fold[2],right)}
 if(caps.some(Boolean))close(last,right);
 if(caps[0]||caps[2])assert(caps[1]===1&&caps[3]===1);
 if(tape)assert(caps.every(k=>k===1));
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
 if(fold[2]>0&&last===0){
   for(const name of ['neck','tip']){
    const m=component(name);
    for(const p of m.outline)for(const z of [-1.5,1.5]){
     const [x,y]=m.xyz(p,z);
     closest=Math.min(closest,y-120);
     assert(y>120 && x>=105.5-1e-6 && x<=191.5+1e-6);
    }
   }
 }
 if(fold[2]===right&&last>0){
   const m=component('tip');
   for(const q of m.outline)for(const dz of [-1.5,1.5])
     assert(m.xyz(q,dz)[2]>=net.floor_z[0]+net.t/2+1-1e-6);
 }
 if(bends[3]===1){
   for(let i=0;i<4;i++){
     const w=i%2?net.b:net.a;
     eq(component('wall'+i).xyz([w,50]),component('wall'+((i+1)%4)).xyz([0,50]));
     const lid=component('lid'+i);
     eq(lid.xyz([w/2,0]),component('wall'+i).xyz([w/2,net.h-(i%2)*net.t]));
     eq(component('base'+i).xyz([w/2,0]),component('wall'+i).xyz([w/2,net.floor_z[i]]));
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
console.log(1+foldSeconds*60,'fold poses. Minimum tongue clearance to the notch edge during insertion:',closest.toFixed(2),'mm');
