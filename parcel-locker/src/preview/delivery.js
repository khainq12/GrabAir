// Render the conceptual two-station demo. R0 CAD remains a separate layout.
import {track,coordinates} from './motion.js';

import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import model from '../model.json';

const el=id=>document.getElementById(id);
const grossLimit=(model.maxParcelG/1000).toLocaleString('vi-VN')+' kg';
const renderer=new T.WebGLRenderer({alpha:true,antialias:true,preserveDrawingBuffer:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));el('stage').appendChild(renderer.domElement);
const scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,1,13000);
cam.up.set(0,0,1);
const orbit=new OrbitControls(cam,renderer.domElement);
scene.add(new T.HemisphereLight(0xfffdf8,0xe5e4e1,1.59));
for(const [x,y,z,c] of [[-1600,-2100,3500,1.69],[1000,1900,1900,1.2]]){const l=new T.DirectionalLight(0xffffff,c);l.position.set(x,y,z);scene.add(l)}

const objects=[]
function panel(w,h,t,holes=[],slots=[],rects=[]){
 let s=new T.Shape();s.moveTo(0,0);s.lineTo(w,0);s.lineTo(w,h);s.lineTo(0,h);s.closePath();
 for(const [x,y,d] of holes){const a=new T.Path();a.absarc(x,y,d/2,0,Math.PI*2,true);s.holes.push(a)}
 for (const [x,y,a,b] of rects){const v=new T.Path();v.moveTo(x,y);v.lineTo(x,y+b);v.lineTo(x+a,y+b);v.lineTo(x+a,y);v.closePath();s.holes.push(v)}
 for (const [x,y] of slots){
   const p=new T.Path();
   for(const [dx,dy,i] of [[20,-4,-1],[20,4,0],[-20,4,1],[-20,-4,2]])
     p.absarc(x+dx,y+dy,3,i*Math.PI/2,(i+1)*Math.PI/2,false);
   p.closePath();s.holes.push(p)
 }
 return new T.ExtrudeGeometry(s,{bevelEnabled:false,depth:t,curveSegments:10})
}
function plane(geo,pl,th){if(pl==='xz'){geo.rotateX(Math.PI/2);geo.translate(0,th,0)}if(pl==='yz'){geo.rotateX(Math.PI/2);geo.rotateZ(Math.PI/2)}return geo}
function mesh(g,a,clr,off=[0,0,0]){
 let o=new T.Mesh(a,new T.MeshStandardMaterial({color:'#'+clr,roughness:.76,metalness:.17,side:T.DoubleSide}));
 if(g.userData.kind==='carton'){
   // Shade internal surfaces of the closed carton. Both cutouts stay open.
   const p=a.getAttribute('position'), n=a.getAttribute('normal'), colors=[];
   for(let i=0;i<p.count;i++){
     const x=p.getX(i)+off[0],y=p.getY(i)+off[1],z=p.getZ(i)+off[2];
     const inner=(x===3&&n.getX(i)>.9)||(x===297&&n.getX(i)<-.9)||
       (y===3&&n.getY(i)>.9)||(y===247&&n.getY(i)<-.9)||
       (z===197&&n.getZ(i)<-.9)||(z<17&&n.getZ(i)>.9);
     const rim=y>=101.99&&y<=148.01&&z>=137.99&&z<=152.01&&Math.abs(n.getX(i))<.9;
     const lum=inner ? 0.026 : rim ? 0.16 : 1;
     colors.push(lum,lum,lum);
   }
   a.setAttribute('color',new T.Float32BufferAttribute(colors,3));
   o.material.vertexColors=true;
 }
 o.position.set(...off);o.add(new T.LineSegments(new T.EdgesGeometry(a,29),new T.LineBasicMaterial({color:0x373634,transparent:true,opacity:.46})));g.add(o)
}
for(let m of model.items){
 if(m.kind==='bolt'||m.kind==='pad'||m.g==='E')continue;
 let g=new T.Group(),[a,b,c]=m.d;
 g.position.set(...m.p);g.userData=m;
 if(m.kind==='bolt'){
   for(const head of [true,false]){let r=head?m.d[(m.axis+1)%3]/2:m.size/2,h=head?m.size:m.d[m.axis]-m.size;
   let geo=new T.CylinderGeometry(r,r,h,10);if(m.axis===0)geo.rotateZ(Math.PI/2);if(m.axis===2)geo.rotateX(Math.PI/2);
   let center=m.d.map(v=>v/2);center[m.axis]=(m.sign===1)===head?h/2:m.d[m.axis]-h/2;mesh(g,geo,m.c,center)}
 }else if(m.kind==='carton'){
  for(const x of [0,297])mesh(g,plane(panel(250,200,3,[],[[125,145]]),'yz',3),m.c,[x,0,0]);
  for(const y of [0,247])mesh(g,new T.BoxGeometry(294,3,200),'E1A258',[150,y+1.5,100]);
  mesh(g,new T.BoxGeometry(294,244,3),'E1B378',[150,125,198.5]);
  for (const [z,points,dz] of model.floor) {
   const path=new T.Shape(points.map(([x,y])=>new T.Vector2(x,y)));
   mesh(g,new T.ExtrudeGeometry(path,{depth:dz,bevelEnabled:false}),['D59C59','B98045','EAB675'][Math.min(2,z/3)],[0,0,z]);
  }
  mesh(g,new T.BoxGeometry(299,42,.4),'C68B46',[150,125,200.2]);
 }else if(m.kind==='pad'){
  const shape=new T.Shape([[0,0],[5,0],[5,c-4],[1,c],[0,c]].map(([q,z])=>new T.Vector2(m.sign>0?q:5-q,z)));
  const geo=new T.ExtrudeGeometry(shape,{depth:40,bevelEnabled:false});
  geo.rotateX(Math.PI/2);geo.translate(0,40,0);
  if(m.axis===1){geo.rotateZ(Math.PI/2);geo.translate(40,0,0)}
  mesh(g,geo,m.c);
 }else if(m.kind==='locator'){
  for(const [top,len,z] of [[3,1,.5],[1.5,1.5,1.75]]){
   const pin=new T.CylinderGeometry(top,3,len,28);
   pin.rotateX(Math.PI/2);mesh(g,pin,m.c,[3,3,z]);
  }
 }else if(m.id==='Z07'){
   for(const [r,h,z] of [[5,35,0],[8,c-35,35]]){
    const shaft=new T.CylinderGeometry(r,r,h,32);shaft.rotateX(Math.PI/2)
    mesh(g,shaft,m.c,[8,8,z+h/2])
   }
 }else if(m.id==='X06'){
   const holes=[7,33].flatMap(x=>[4,30].map(y=>[x,y,4.5]))
   mesh(g,panel(a,b,1.5,holes.concat([[20,17,6]])),m.c)
   mesh(g,panel(a,b,c-1.5,holes),m.c,[0,0,1.5])
 }else if(m.id==='L17'){
  // Through features in the 3 mm substrate are covered by a 1 mm skin.
  const p=model.parts.L17
  mesh(g,panel(310,260,3,p.holes,[],p.windows),'929d9c')
  mesh(g,new T.BoxGeometry(310,260,1),'dce1dc',[155,130,3.5])
  const lip=(x,y,w,h,r,col)=>mesh(g,new T.BoxGeometry(w,h,r),col,[x,y,r/2+4])
  for(const t of [-1,1]){
   lip(155+153.5*t,128.5,3,257,12,'2e6466')
   for(const u of [55,205])lip(155+151*t,u,2,40,9,'d38b42')
   lip(155+75*t,2.5,40,5,5,'2e6466')
   lip(155+75*t,256,40,2,9,'d38b42')
  }
  lip(155,258.5,310,3,12,'2e6466')
 }else if(m.kind==='plate'){
  let p=model.parts[m.id];mesh(g,plane(panel(p.w,p.h,p.th,p.holes,[],p.windows),m.plane,p.th),m.c)
 }else{
 let geo;
 if(m.kind==='cylinder'){let r=m.d[(m.axis+1)%3]/2;geo=new T.CylinderGeometry(r,r,m.d[m.axis],32);if(m.axis===0)geo.rotateZ(Math.PI/2);if(m.axis===2)geo.rotateX(Math.PI/2)}
 else geo=new T.BoxGeometry(a,b,c);
 mesh(g,geo,m.c,[a/2,b/2,c/2]);
 }
 if(m.id==='L12'||m.id==='E20a'){
 const label=document.createElement('canvas');label.width=384;label.height=160;const ctx=label.getContext('2d');ctx.fillStyle=m.id==='L12'?'#383735':'#252524';ctx.fillRect(0,0,384,160);ctx.fillStyle='white';ctx.textAlign='center';ctx.font=m.id==='L12'?'bold 112px Arial':'bold 71px Arial';ctx.fillText(m.id==='L12'?(m.p[0]<725?'A':'B')+(m.p[2]>1200?'1':m.p[2]>750?'2':'3'):'GrabAir',192,115);
 let tx=new T.CanvasTexture(label);tx.colorSpace=T.SRGBColorSpace;let tag=new T.Mesh(new T.PlaneGeometry(a,c),new T.MeshBasicMaterial({map:tx}));tag.rotation.x=Math.PI/2;tag.position.set(a/2,-.2,c/2);g.add(tag)
 }
 if(m.id==='X04')g.children[0].material.color.setHex(0xff8731)
 if(m.id==='L07')g.children[0].material.color.setHex(0x406579)
 scene.add(g);objects.push(g)
}
const guards=[];
for(const side of [-1,1])for(const [k,z] of [1160,740,320].entries()){
 const part=new T.Group(),slot=(side===-1?'A':'B')+(k+1);
 part.position.set(725+side*450,300,z);
 if(side===1)part.rotation.z=Math.PI;
 part.userData={id:'U · '+slot,g:'guard',slot,d:[350,264,3]};
 const p=new T.Shape();
 p.moveTo(-175,-132);p.lineTo(175,-132);p.lineTo(175,-65);p.lineTo(-115,-65)
 p.absarc(-115,-55,10,-Math.PI/2,-Math.PI,true);p.lineTo(-125,55)
 p.absarc(-115,55,10,Math.PI,Math.PI/2,true);p.lineTo(175,65);p.lineTo(175,132);p.lineTo(-175,132);p.closePath();
 mesh(part,new T.ExtrudeGeometry(p,{depth:3,bevelEnabled:false,curveSegments:12}),'009b7b',[0,0,-33])
 for(const s of [-1,1])mesh(part,new T.BoxGeometry(286,3,18),'00775e',[30,66.5*s,-42])
 scene.add(part);guards.push(part)
}
const baseTrack=track;
function animation(slot,mode){
 const raw=baseTrack(slot,mode),out=mode==='dispatch',incoming=mode==='receive';
 if(!out&&!incoming)return raw;
 const ease=x=>(x=Math.min(1,Math.max(0,x)),x*x*(3-2*x))
 return {duration:raw.duration+8,sample(seconds){
  const t=seconds-(out?8:0);
  const v=raw.sample(t);
  v.time=t;v.angle=0;
  // Preserve the 1550 mm transfer datum with the new cover.
  const level=[0,1160,740,320][Number(slot[1])]
  const dz=Math.max(0,(v.pz-(level+8))/(1547-level-8))
  v.z-=dz;v.pz-=dz;if(!v.carrying)v.bz=v.pz+4;
  if(t<0||t>raw.duration){
    const u=out?seconds:raw.duration+8-seconds
    v.angle=(ease(u/1.4)-ease((u-6.2)/1.5))*Math.PI*.51
    v.by=-770*(1-ease((u-1.45)/3.65));
    v.bz=v.pz+4+18*(1-ease((u-5.1)/.9));
    v.label=out?(u<1.4?'Mở ngăn '+slot:u<5.1?'Đặt hộp vào '+slot:u<6.2?'Hạ hộp xuống khay':'Đóng cửa '+slot)
      :(u>=6.2?'Mở ngăn '+slot:u>1.4?'Lấy hộp khỏi '+slot:u>0?'Đóng cửa '+slot:'Đã nhận hàng');
  }
  return v;
 }}
}
function setDoors(o,m,angle,center,level){
 if(m.g!=='D')return;
 o.rotation.z=0;
 const cx=m.p[0]+m.d[0]/2,cz=m.p[2]+m.d[2]/2;
 if(Math.abs(cx-center)>210||cz<level-157||cz>level+249||!angle)return;
 const side=center===275?-1:1,hinge=center+side*197,a=angle*side;
 const x=m.p[0]-hinge,y=m.p[1]-.75;
 o.position.set(hinge+x*Math.cos(a)-y*Math.sin(a),.75+x*Math.sin(a)+y*Math.cos(a),m.p[2]);
 o.rotation.z=a;
}


const skids=new T.Group(),clamps=[]
scene.add(skids)
for(const s of [-1,1]){
 const block=(x,y,z,w,d,h,col)=>mesh(skids,new T.BoxGeometry(w,d,h),col,[s*x,y,z])
 block(310,0,12.5,25,500,25,'233338')
 for(const y of [-165,165]){
  block(310,y,108,16,16,166,'525e62')
  block(155,y,217,322,25,30,'37484c')
  block(310,y,35,30,42,20,'d58d39')
 }
 block(310,0,198,48,398,31,'47545a')
 block(220,0,232,56,310,35,'506065')
 block(220,14,207,38,31,56,'59686e')
 block(222,13,165,48,39,45,'172934') // servo
 block(242,13,165,15,40,45,'236195')
 block(186,0,194,16,19,65,'495657')
 for(const z of [157.5,172.5])block(186,0,z,20,32,7,'1f3139')
 const slide=new T.Group(),arm=new T.Group()
 arm.position.set(s*222,-12,165)
 skids.add(slide,arm)
 const part=(obj,geo,col,x,y,z)=>mesh(obj,geo,col,[s*x,y,z])
 part(slide,new T.BoxGeometry(64,8,7),'bc7320',-32,0,0)
 part(slide,new T.BoxGeometry(26,30,7),'f39b2f',-51,0,0)
 part(slide,new T.BoxGeometry(10,17,7),'d99233',0,-10,0)
 for(const edge of [-1,1]){
   part(slide,new T.BoxGeometry(4,6,46),'e89932',edge*5.5,-21,10)
   part(slide,new T.BoxGeometry(15,6,4),'e89932',0,-21,edge*21+10)
 }
 part(arm,new T.BoxGeometry(18,5,7),'b5c2c4',9,0,0);
 part(arm,new T.CylinderGeometry(6,9,10,20),'4d5d66',0,0,0)
 part(arm,new T.CylinderGeometry(3,3,14,20),'d9e1e4',18,-7,0)
 clamps.push({arm,slide,s})
}
function grip(k){
 for(const {s,arm,slide} of clamps){
  const theta=k*Math.PI
  arm.rotation.y=-s*theta;
  slide.position.set(s*(222+18*Math.cos(theta)),0,165)
 }
}

// Schematic hexacopter. Dimensions in mm. Only the two skids are the locker interface.
const propellers=[],PI=Math.PI;
const ease=x=>(x=Math.max(0,Math.min(1,x)),x*x*(3-2*x))
const mix=(a,b,u)=>a+(b-a)*u
function cylinder(r1,r2,h){const g=new T.CylinderGeometry(r1,r2,h,28);g.rotateX(PI/2);return g}
function bodyHull(z,w,d,h,col,bevel){
 const shape=new T.Shape(),x=w/2,y=d/2,a=Math.min(w,d)*.19;
 for(const [i,[u,v]] of [[-x,-y+a],[-x+a,-y],[x-a,-y],[x,-y+a],[x,y-a],[x-a,y],[-x+a,y],[-x,y-a]].entries())i?shape.lineTo(u,v):shape.moveTo(u,v)
 shape.closePath()
 mesh(skids,new T.ExtrudeGeometry(shape,{depth:h,bevelEnabled:!!bevel,bevelSegments:3,bevelSize:bevel,bevelThickness:bevel}),col,[0,0,z])
}
const armColor='303b40',green='00806b';
for(let i=0;i<6;i++){
 const beam=new T.Group(),angle=PI*i/3,sign=i%2?-1:1;
 beam.rotation.z=angle;skids.add(beam)
 const tube=cylinder(19,19,344);tube.rotateY(PI/2);
 mesh(beam,tube,armColor,[305,0,292])
 for(const x of [178,417,444])mesh(beam,new T.BoxGeometry(17,44,43),x===417?green:'222a2b',[x,0,292])
 mesh(beam,new T.BoxGeometry(89,48,16),'47545a',[467,0,303])
 for(const [r1,r2,h,col,z] of [[36,32,13,'182328',316],[32,32,13,'b48047',329],[31,33,23,'243037',346],[23,28,7,'455258',361],[8,8,14,'1f282f',369]])mesh(beam,cylinder(r1,r2,h),col,[480,0,z])
 const motor=new T.Group();motor.position.set(480,0,375);beam.add(motor)
 for(const t of [-1,1]){
   const blade=new T.Shape()
   blade.moveTo(2,-8);blade.bezierCurveTo(60,-19,120,-25,201,-10);blade.lineTo(203,1)
   blade.bezierCurveTo(155,2,82,22,27,12);blade.lineTo(2,8);blade.closePath();
   const geo=new T.ExtrudeGeometry(blade,{depth:3.5,bevelEnabled:false,curveSegments:7});
   for(let j=0;j<geo.attributes.position.count;j++){
    const p=geo.attributes.position;p.setZ(j,p.getZ(j)+p.getY(j)*sign*(.25-.00085*p.getX(j)))
   }
   geo.computeVertexNormals();if(t<0)geo.rotateZ(PI);mesh(motor,geo,'222e34')
   mesh(motor,new T.BoxGeometry(9,14,4),'ecb060',[t*184,-4*t,2])
 }
 mesh(motor,cylinder(10,16,15),'45545a',[0,0,9])
 const disc=new T.Mesh(new T.CircleGeometry(203,64),new T.MeshBasicMaterial({color:0x334448,transparent:true,opacity:.115,side:T.DoubleSide,depthWrite:false}))
 disc.position.set(480,0,376);beam.add(disc)
 propellers.push({motor,disc,sign,offset:.23+Math.sin(i*9)*1.27})
}
bodyHull(246,425,340,20,'273438',5)
bodyHull(271,360,321,54,'3b4b50',8)
bodyHull(327,369,320,9,green,3)
bodyHull(344,348,296,38,'e8ede8',10)
bodyHull(398,202,153,23,'354449',5)
for(const s of [-1,1]){
 mesh(skids,new T.BoxGeometry(26,119,23),green,[s*131,-21,392])
 for(let i=0;i<4;i++)mesh(skids,new T.BoxGeometry(40,9,24),'24353c',[s*96,-167,289+i*7])
 mesh(skids,new T.BoxGeometry(53,8,15),s<0?'e7643f':'00c89c',[s*65,-164,360])
}
mesh(skids,new T.BoxGeometry(67,34,43),'1d2c32',[0,-174,304])
for(const [r,y,col] of [[20,-195,'434f53'],[14,-203,'142a36'],[8,-209,'488299']]){
 const g=cylinder(r,r,11);g.rotateX(PI/2);mesh(skids,g,col,[0,y,304])
}
mesh(skids,cylinder(7,7,41),'293e44',[0,53,443]);mesh(skids,cylinder(30,34,14),'eeeae1',[0,53,469])
function aircraft(u,a,b){
 const h=1300,leg=u<48?a:b,carrier=u>=33&&u<69;
 let x=(u<48?-h:h)+leg.dx,y=leg.dy,alt=leg.alt,yaw=0
 if(u<17){
  const p=ease((17-u)/5); x-=p*1660;alt+=p*570;y+=p*245
 }else if(u>=44&&u<=53){
  const p=ease((u-44)/9)
  x=62+mix(-h,h,p);y=-48+Math.sin(PI*p)*110;alt=260+Math.sin(PI*p)*172
 }else if(u>80){
  const p=ease((u-80)/5); x+=p*1660;alt+=p*570;y+=p*245
 }
 if(u<19)yaw=-.19*(1-ease((u-15.3)/3.5))
 else if(u>=42&&u<55)yaw=.2*ease((u-42)/4)*(1-ease((u-51.1)/3.6))
 else if(u>78)yaw=-.14*ease((u-78)/4)
 skids.position.set(x,y,1530+alt);skids.rotation.z=yaw
 skids.visible=u>11.95&&u<85.05
 // Start only after the centering bars retract. Spin down before the bars touch.
 const spin=(u<19.78?1-ease((u-19)/.78):0)+ease((u-42)/.68)*(1-ease((u-55)/.78))+ease((u-78)/.68)
 function accel(t){return t<=0?0:t>=1?t-.5:t*t*t-.5*t*t*t*t}
 const wave=u-.78*accel((u-19)/.78)+.68*accel((u-42)/.68)-.78*accel((u-55)/.78)+.68*accel((u-78)/.68)
 for(const p of propellers){p.motor.rotation.z=p.offset+wave*18.7*p.sign;p.disc.visible=spin>.24}
 const engagement=ease((u-31.42)/1.35)*(1-ease((u-67.46)/1.34))
 grip(engagement)
 if(carrier){
  parcel.position.set(x,y,1550+alt);parcel.rotation.z=yaw
 }else{
  const v=u<33?a:b
  parcel.position.set((u<33?-h:h)+v.bx,v.by,v.bz)
  parcel.rotation.z=0
 }
 parcel.visible=u>1.15&&u<94.85;
 const reveal=ease((u-1.15)/.77)*(1-ease((u-94.08)/.77))
 if(reveal<1||previousReveal<1)parcel.traverse(m=>{if(m.material){m.material.transparent=m.isLineSegments||reveal<1;m.material.opacity=(m.isLineSegments?.44:1)*reveal}})
 previousReveal=reveal
}
let previousReveal=0


// The same carton changes parent reference at both hand-offs.

const parcel=new T.Group(),boxObj=objects.find(o=>o.userData.g==='K')
boxObj.position.set(-150,-125,0);parcel.add(boxObj);scene.add(parcel)
const racks=[]
for(const i of [0,1]){
 const rack=new T.Group()
 rack.position.set((i?1300:-1300)-725,-300,0)
 for(const o of [...objects,...guards])if(o!==boxObj)rack.add(i?o.clone():o)
 racks.push(rack);scene.add(rack)
}
const V=(...a)=>new T.Vector3(...a)
function shadow(w,h,x,y,z,alpha=.23){
 const c=document.createElement('canvas');c.width=256;c.height=256;const x2=c.getContext('2d')
 const grad=x2.createRadialGradient(128,128,0,128,128,128)
 for(const [t,a] of [[0,alpha],[.62,alpha*.6],[1,0]])grad.addColorStop(t,'rgba(40,36,30,'+a+')')
 x2.fillStyle=grad;x2.fillRect(0,0,256,256)
 const plane=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),transparent:true,depthWrite:false}))
 plane.position.set(x,y,z);scene.add(plane);return plane
}
const bases=[shadow(2440,1510,-1300,100,-2),shadow(2440,1510,1300,100,-2)]
const shade=shadow(1040,850,0,0,1530.8,.2)
let loader,receiver
function tracks(){
 loader=animation(el('source').value,'dispatch')
 receiver=animation(el('target').value,'receive')
}
tracks()
const end=96
let clock=0,play=false,frame,prior,cameraMode='follow',viewWidth=1000
const keys=[
 [0,-1300,-260,780,2010,.28,.27],[6,-1300,-180,790,1900,.28,.28],
 [9,-1300,0,780,2150,.33,.26],[14,-1300,0,820,2180,.38,.26],
 [17,-1300,0,1530,2180,.41,.28],[20,-1300,0,1650,1860,.49,.29],
 [24,-1300,0,1660,1910,.55,.28],[27,-1300,0,1380,2220,.5,.24],
 [30,-1300,0,1700,1400,.62,.22],[31.4,-1202,0,1704,492,.94,.03],
 [33,-1202,0,1704,492,.94,.03],[35.8,-1300,0,1700,1790,.63,.24],
 [41,-1300,0,1660,1950,.38,.27],[43.5,-1300,0,1630,2450,.21,.23],
 [46.6,0,0,1190,3130,.11,.23],[50.5,0,0,1190,3130,.11,.23],
 [53,1300,0,1720,2200,-.42,.26],[57,1300,0,1600,1850,-.5,.3],
 [61,1300,0,1610,1980,-.6,.26],[64,1300,0,1450,1990,-.6,.28],
 [66.9,1202,0,1704,492,-.94,.03],[69.45,1202,0,1704,492,-.94,.03],
 [72,1300,0,1570,1940,-.52,.26],[78,1300,0,1650,2000,-.4,.31],
 [81.5,1300,0,900,2210,-.38,.32],[87.5,1300,0,810,2150,-.36,.28],
 [90,1300,-260,795,1990,-.32,.26],[96,1300,-265,790,1980,-.31,.26]]
function sampleKeys(line,t){
 const i=line.findIndex(k=>k[0]>t)
 if(i<0)return line.at(-1).slice(1)
 if(!i)return line[0].slice(1)
 const a=line[i-1],b=line[i],p=ease((t-a[0])/(b[0]-a[0]))
 return a.slice(1).map((v,j)=>mix(v,b[j+1],p))
}
function fit(){
 const w=el('stage').clientWidth,h=el('stage').clientHeight,r=w/h
 const v=viewWidth*.5*Math.max(1,.99/r)
 Object.assign(cam,{left:-v*r,right:v*r,top:v,bottom:-v});cam.updateProjectionMatrix()
}
function camera(x,y,z,span,az,pitch){
 const dist=4600
 orbit.target.set(x,y,z);cam.position.set(x+dist*Math.sin(az)*Math.cos(pitch),y-dist*Math.cos(az)*Math.cos(pitch),z+dist*Math.sin(pitch))
 cam.zoom=1;viewWidth=span;fit();orbit.update()
}
function render(u){
 const a=loader.sample(u),b=receiver.sample(u-44)
 const trayView=cameraMode==='tray'||cameraMode==='bottom'
 const follow=cameraMode==='follow'

 for(let j=0;j<2;j++){
  const slot=el(j?'target':'source').value,center=slot[0]==='A'?275:1175,level=[0,1160,740,320][+slot[1]]
  const rack=racks[j],v=j?b:a
  rack.visible=trayView?!j:(!follow||manual||(j?u>44:u<53));bases[j].visible=!trayView&&rack.visible
  const cut=el('cut').checked||(j?(u>=46&&u<87.85):(u>=7.95&&u<51.85))
  for(const o of rack.children){
   const m=o.userData,g=m.g
   if(g==='guard'){o.visible=!trayView&&el('guard').checked;continue}
   o.visible=!(cut&&(g==='P'||g==='D'||g==='S'))
   if(trayView){
    o.visible=m.slot===slot
    if(o.visible)o.position.set(center-155,170,level)
    continue
   }
   if(!o.visible)continue
   o.position.set(...coordinates(m,v,slot))
   setDoors(o,m,v.angle,center,level)
  }
 }
 aircraft(u,a,b)
 shade.visible=!trayView&&skids.visible&&Math.abs(skids.position.x)>995&&Math.abs(skids.position.x)<1570
 shade.position.x=skids.position.x;shade.position.y=skids.position.y;shade.material.opacity=Math.max(.05,1-(skids.position.z-1530)/630)

 if(trayView){
   parcel.visible=skids.visible=false
   const source=el('source').value
   if(!manual)camera(-1300+(source[0]==='A'?-450:450),0,[0,1160,740,320][Number(source[1])]+4,362,.61,cameraMode==='bottom'?-.82:.84)
 }else if(!manual){
   if(follow)camera(...(sampleKeys(keys,u)))
   if(cameraMode==='world')camera(0,0,1170,Math.max(2870,4600*el('stage').clientHeight/el('stage').clientWidth),.145,.27)
   if(cameraMode==='drone')camera(skids.position.x,skids.position.y,skids.position.z+200,1220,.54,.356)
   if(cameraMode==='grip')camera(skids.position.x,skids.position.y,skids.position.z+173,510,.65,.05)
 }
 el('stageName').textContent=trayView?(cameraMode==='bottom'?'Mặt dưới':'Mặt đặt hộp'):
     u<13?a.label:u<17?'Đưa khay về thang':u<44?a.label:u<53?'Bay đến trạm giao':b.label
 el('scrub').value=u*100;el('clock').textContent=Math.round(u/end*100)+'%'
 renderer.render(scene,cam)
}
let manual=false
function resize(){renderer.setSize(el('stage').clientWidth,el('stage').clientHeight);render(clock)}
function pause(){play=false;cancelAnimationFrame(frame);el('play').textContent='Chạy'}
function tick(time){
 if(!play)return
 clock=Math.min(end,clock+Math.min(.32,(time-prior)/1000)*Number(el('speed').value))
 prior=time;render(clock)
 if(clock>=end)pause();else frame=requestAnimationFrame(tick)
}
function jump(t,k='follow'){
 pause();manual=false;clock=t;cameraMode=k;el('camera').value=k;render(clock)
}
el('play').onclick=()=>{
 if(play)return pause()
 if(clock>=end)clock=0
 if(['tray','bottom'].includes(cameraMode))jump(0)
 play=true;prior=performance.now();el('play').textContent='Dừng';frame=requestAnimationFrame(tick)
}
el('scrub').max=end*100
el('scrub').oninput=e=>jump(+e.target.value/100,cameraMode)
el('camera').onchange=e=>{
 const k=e.target.value
 jump(k==='grip'?32.3:k==='drone'?19.8:k==='world'?48:clock,k)
}
for(const btn of document.querySelectorAll('[data-t]'))btn.onclick=()=>jump(+btn.dataset.t,btn.dataset.k||'follow')
for(const id of ['source','target','guard','cut'])el(id).onchange=()=>{tracks();render(clock)}
el('home').onclick=()=>jump(0)
orbit.addEventListener('start',()=>{pause();manual=true})
orbit.addEventListener('change',()=>{if(manual)renderer.render(scene,cam)})
window.addEventListener('resize',resize)
window.seekDelivery=jump
window.inspectDelivery=()=>({clock,parcel:parcel.position.toArray(),drone:skids.position.toArray(),yaw:skids.rotation.z,
 jaws:clamps.map(c=>c.slide.position.x),trays:racks.flatMap(r=>r.children.filter(x=>x.userData.id==='L17').map(t=>t.position.toArray()))})
clock=0;resize()
