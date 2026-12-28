// Developed dimensions use crease centrelines in mm, not outer wall dimensions.
// The thin scores are ideal hinges. Short hinge offsets represent crushed board.
const {sin,cos,PI,hypot}=Math;
export const foldSeconds=26;
export function poseBlank(blank,seconds){
 const {a,b,h,t,g,flap,floor_z,flaps,knee,knuckle,tab,slot}=blank;
 const p=PI/2;
 const ease=(start,end)=>{
   const q=Math.max(0,Math.min(1,(seconds-start)/(end-start)));
   return q*q*(3-2*q);
 };
 const wrap=p*ease(1.5,5),glue=p*ease(.6,1.6),rotate=ease(3.3,6.3);
 const turn=ease(14.1,17.6),finish=ease(19.8,21.6);
 const az=-.49*rotate+.77*turn+.52*finish;
 const pitch=1.10*rotate-2.43*turn+.8*finish+2.1*(ease(19.5,20.55)-ease(21.7,23.15));
 const parts=[];
 const stages=[
  [.6,'Phôi 493 × 1123 mm'],[1.5,'Gập tai dán 35 mm'],[5.35,'Khép thân hộp và dán mép'],
  [6.4,'Nhìn từ đáy'],[8.1,'Gập tai có rãnh'],[10.1,'Gập hai tai bên'],
  [11.7,'Gập lưỡi gài 105°'],[14.1,'Đưa lưỡi qua rãnh'],[17.6,'Nhìn vào trong hộp'],
  [19.8,'Gập đầu lưỡi lên tai đỡ'],[21.6,'Đáy đã gài'],[23.2,'Gập hai nắp ngắn'],
  [25,'Gập hai nắp dài'],[26.1,'Dán đường nối nắp']];
 const fold=[p*ease(6.4,8),p*ease(8.1,9.55),p*ease(11.7,14),p*ease(8.55,10)];
 const first=p*ease(10.1,11.6)+PI/12*(ease(10.1,11.6)-ease(14,15.25)),last=p*ease(17.6,19.45);
 function panel(name,outline,color,origin,u,v,holes=[],th=t){
   const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
   const xyz=([x,y],z=0)=>origin.map((c,j)=>c+x*u[j]+y*v[j]+z*n[j]);
   parts.push({name,outline,color,origin,u,v,n,holes,th,xyz});
 }
 const rect=(l,r,depth)=>[[l,0],[r,0],[r,depth],[l,depth]];
 let x=0,y=0;
 for(const [i,w] of [a,b,a,b].entries()){
   const ang=wrap*i,ux=[cos(ang),sin(ang),0],uz=[0,0,1],z=floor_z[i];
   const from=(v,Z)=>[x-v*sin(ang),y+v*cos(ang),Z];
   const axis=r=>[-sin(ang)*sin(r),cos(ang)*sin(r),-cos(r)];
   const holes=[];
   if(i%2){
     const [W,H,R,Z]=slot,ring=[];
     for(let [q,r,k] of [[1,1,0],[-1,1,1],[-1,-1,2],[1,-1,3]])
       for(let j=0;j<=10;j++)ring.push([w/2+q*(W/2-R)+R*cos((k+j/10)*p),Z+r*(H/2-R)+R*sin((k+j/10)*p)]);
     holes.push(ring);
   }
   const l=i===0?0:2,r=i===3?w:w-2;
   let wall=[[0,2*t],[w,2*t],[w,h],[0,h]];
   if(i>0)wall=[[0,2*t],[l,2*t],[l,z],[r,z],...(i===3?[]:[[r,2*t],[w,2*t]]),[w,h],[0,h]];
   panel('wall'+i,wall,'d89e5b',from(0,0),ux,uz,holes);
   const cap=i%2?ease(21.6+(i===3?.38:0),22.75+(i===3?.38:0)):ease(23.2+(i===2?.32:0),24.55+(i===2?.32:0));
   // A 6 mm flexible band lets the inner lid sit one board thickness lower.
   const spin=PI-p*cap,roll=spin-(i%2?Math.asin(t/6)*cap:0);
   panel('hinge'+i,rect(l,r,6),'dca45f',from(0,h),ux,axis(roll));
   panel('lid'+i,rect(l,r,flap-6),'dda662',from(6*sin(roll),h-6*cos(roll)),ux,axis(spin));
   const f=flaps[i],angle=fold[i],bottom=i===2?f.slice(0,7).concat(f.slice(13)):f;
   panel('base'+i,bottom,['dda15d','c08c50','dda35c','c08c50'][i],from(0,z),ux,axis(angle));
   if(i===2){
     const U=knee*sin(angle),Z=-knee*cos(angle),R=angle+first,D=knuckle-knee;
     panel('neck',rect(...tab,D),'995321',from(U,Z),ux,axis(R));
     const end=[[tab[0],0],...f.slice(8,12).map(([u,d])=>[u,d-knuckle]),[tab[1],0]];
     panel('tip',end,'bf6620',from(U+D*sin(R),Z-D*cos(R)),ux,axis(R-last));
   }
   x+=w*cos(ang);y+=w*sin(ang);
 }
 // Offset the lap inside the closing wall, with a short connecting band.
 const roll=glue+Math.asin(t/6)*ease(.6,1.6);
 const du=[-cos(roll),sin(roll),0];
 panel('joint',[[0,6],[6,6+60/g],[6,h-60/g],[0,h]],'bd8544',[0,0,0],du,[0,0,1]);
 panel('tab',[[0,6+60/g],[g-6,16],[g-6,h-10],[0,h-60/g]],'b57838',du.map(v=>v*6),[-cos(glue),sin(glue),0],[0,0,1]);
 const tape=ease(25,25.94);
 if(tape>0)panel('tape',rect(0,a*tape,42),'b77e40',[0,b/2-21,h+t/2+.16],[1,0,0],[0,1,0],[],.25);
 const section=[[0,0]];
 for(const [d,r] of [[knee,fold[2]],[knuckle-knee,fold[2]+first],[flaps[2][9][1]-knuckle,fold[2]+first-last]]){
   const [s,z]=section.at(-1);section.push([s+d*sin(r),z-d*cos(r)]);
 }
 const front=[[b,floor_z[0]],[b-flaps[0][4][1]*sin(fold[0]),floor_z[0]-flaps[0][4][1]*cos(fold[0])]];
 return {parts,az,pitch,section,front,detail:ease(5.3,6.4)-ease(19.8,21.5),label:stages.find(([s])=>seconds<s)?.[1]||'Đã đóng nắp'};
}
