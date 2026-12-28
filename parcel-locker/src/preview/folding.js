// Developed dimensions use crease centrelines in mm, not outer wall dimensions.
// The thin scores are ideal hinges. Short hinge offsets represent crushed board.
const {sin,cos,PI}=Math;
export const foldSeconds=36;
export const foldSteps=[
 [0,'Phôi carton'],[1,'Gập tai dán'],[2.5,'Dựng hông thứ nhất'],
 [4.1,'Gập mặt sau'],[5.7,'Dán hông còn lại'],[7.6,'Lật đáy lên'],
 [9.8,'Gập cánh có rãnh'],[12,'Gập cánh bên trái'],[13.6,'Gập cánh bên phải'],
 [15.3,'Bẻ lưỡi gài'],[17.1,'Luồn lưỡi qua rãnh'],[19.65,'Dựng thẳng lưỡi'],
 [20.9,'Kiểm tra đáy'],[21.8,'Lật miệng hộp lên'],[24.4,'Gài đầu lưỡi từ bên trong'],
 [26.3,'Đáy đã khóa'],[27.5,'Gập nắp ngắn thứ nhất'],[28.9,'Gập nắp ngắn còn lại'],
 [30.4,'Gập nắp dài thứ nhất'],[32,'Gập nắp dài còn lại'],[33.8,'Dán kín nắp'],[35.3,'Đã đóng hộp']
];
export function poseBlank(blank,seconds){
 const {a,b,h,t,g,flap,floor_z,flaps,knee,knuckle,tab,slot}=blank;
 const p=PI/2;
 const ease=(start,end)=>{
   const q=Math.max(0,Math.min(1,(seconds-start)/(end-start)));
   return q*q*(3-2*q);
 };
 // Each score is the parent of the rest of the strip. Complete one fold
 // before touching the next, including the two independent scores on the lock.
 const glue=ease(1,2.25);
 const bends=[0,ease(2.5,4),ease(4.1,5.6),ease(5.7,7.3)];
 const fold=[ease(9.8,11.7),ease(13.6,15.05),ease(17.1,19.45),ease(12,13.4)].map(k=>p*k);
 const first=p*ease(15.3,16.85)+PI/12*(ease(15.3,16.85)-ease(19.65,20.65));
 const last=p*ease(24.4,26.15);
 const caps=[ease(30.4,31.85),ease(27.5,28.75),ease(32,33.55),ease(28.9,30.15)];
 // Keep the view still while a lock moves. Turn to the inside only after
 // the tip has cleared the central gap. The box stays upright for closing.
 const inspect=ease(21.8,24.2),upright=ease(26.5,27.45);
 const az=.54*ease(.85,2.55)-.97*ease(5.2,7.55)+.23*ease(19.5,21.55)+.84*upright;
 const pitch=-.8*ease(.85,3.9)+1.98*ease(7.6,9.7)+.24*ease(20.65,21.55)-2.86*inspect+.62*upright+.29*ease(33.6,35.5);
 const [stage,label]=foldSteps.filter(([at])=>seconds>=at).at(-1)??foldSteps[0];
 const parts=[];
 function panel(name,outline,color,origin,u,v,holes=[],th=t){
   const n=[u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0]];
   const xyz=([x,y],z=0)=>origin.map((c,j)=>c+x*u[j]+y*v[j]+z*n[j]);
   parts.push({name,outline,color,origin,u,v,n,holes,th,xyz});
 }
 const rect=(l,r,depth)=>[[l,0],[r,0],[r,depth],[l,depth]];
 let x=0,y=0,ang=0;
 for(const [i,w] of [a,b,a,b].entries()){
   ang+=bends[i]*p;
   const ux=[cos(ang),sin(ang),0],uz=[0,0,1],z=floor_z[i];
   const from=(v,Z)=>[x-v*sin(ang),y+v*cos(ang),Z];
   const axis=r=>[-sin(ang)*sin(r),cos(ang)*sin(r),-cos(r)];
   const holes=[];
   if(i%2){
     const [W,H,R,Z]=slot,ring=[];
     for(let [q,r,k] of [[1,1,0],[-1,1,1],[-1,-1,2],[1,-1,3]])
       for(let j=0;j<=10;j++)ring.push([w/2+q*(W/2-R)+R*cos((k+j/10)*p),Z+r*(H/2-R)+R*sin((k+j/10)*p)]);
     holes.push(ring);
   }
   const l=2,r=w-2;
   const top=h-(i%2?t:0);
   const wall=[[0,2*t],...(i?[[l,2*t],[l,z],...(i===3?[[w,z]]:[[r,z],[r,2*t]])]:[]),
     [w,2*t],[w,h-t],...(i%2?[]:[[r,h-t],[r,h],[l,h],[l,h-t]]),[0,h-t]];
   panel('wall'+i,wall,'d89e5b',from(0,0),ux,uz,holes);
   // Inner lids are scored one board thickness below the outer pair.
   panel('lid'+i,rect(l,r,flap+h-top),'dda662',from(0,top),ux,axis(PI-p*caps[i]));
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
 const roll=(p+Math.asin(t/6))*glue;
 const du=[-cos(roll),sin(roll),0];
 panel('joint',[[0,10],[6,10+36/g],[6,h-7-36/g],[0,h-7]],'bd8544',[0,0,0],du,[0,0,1]);
 panel('tab',[[0,10+36/g],[g-6,16],[g-6,h-13],[0,h-7-36/g]],'b57838',du.map(v=>v*6),[-cos(glue*p),sin(glue*p),0],[0,0,1]);
 const tape=ease(33.8,35.2);
 if(tape>0)panel('tape',rect(0,a*tape,42),'b77e40',[0,b/2-21,h+t/2+.16],[1,0,0],[0,1,0],[],.25);
 // Extract the profile from the posed pieces themselves, in the middle
 // plane of the carton. Horizontal ordinate is distance from the rear wall.
 const profile=(name,length)=>{
   const m=parts.find(part=>part.name===name);
   return [0,length].map(d=>{const [,Y,Z]=m.xyz([a/2,d]);return [b-Y,Z]});
 };
 const rear=profile('base2',knee),neck=profile('neck',knuckle-knee);
 const tip=profile('tip',Math.max(...flaps[2].map(q=>q[1]))-knuckle);
 const section=[...rear,neck[1],tip[1]],front=profile('base0',flaps[0][4][1]);
 return {parts,az,pitch,section,front,detail:ease(8.2,9.7)-ease(26.5,27.45),
   stage,label,fold,first,last,caps,bends,glue,tape,
   focus:ease(9.38,9.75)-ease(21.55,21.8),target:[a/2,b/2,57],
   zoom:ease(18.45,19.2)};
}
