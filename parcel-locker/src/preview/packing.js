// The left-hand view shows the customer first. The other view stays on D1.
// The packing shelf is a concept attachment outside the six parcel doors.
export const packStart=1.15, extra=20, packEnd=extra+3.3
export const packSteps=[
 [0,'Đến bàn đóng gói'],[3.25,'Đặt hàng lên bàn'],[5.15,'Lấy hộp rỗng'],
 [8.25,'Nhấc hàng'],[10.85,'Đặt hàng vào hộp'],[12.6,'Gập hai nắp ngắn'],
 [14.8,'Gập hai nắp dài'],[17.2,'Dán kín hộp'],[18.75,'Mang hộp tới đầu đọc']
]
export function packingKit({T,scene,group,cube,blob,body,shadow,ease,V,stick,joint}){
 const desk=group(scene),carton=group(scene),goods=group(scene),customer=group(scene)
 const ink=0x25343c,cream=0xf0eee5,kraft=0xc58b4c,edge=0x85532d
 const sky=0x3945af,skin=0xcd8960,shirt=0xd05b32
 const foot=shadow(990,1190,280,-315,-1),clientFoot=shadow(630,500,0,0,-1)
 const base=830
 cube(desk,ink,315,-32,404,506,572,808,17)
 cube(desk,cream,315,-321,444,472,24,691,9)
 cube(desk,ink,314,-342,711,163,18,16)
 cube(desk,ink,307,-277,809,715,1064,36,11)
 cube(desk,cream,307,-277,826,710,1060,8,3)
 // A shelf with an open front and a raised back. The carton slides on the table.
 cube(desk,ink,284,121,1039,533,34,420)
 for(const s of [-1,1])cube(desk,cream,284+s*256,-100,1039,21,450,420,5)
 cube(desk,cream,284,-100,1253,540,451,27,7)
 cube(desk,ink,284,-332,1239,535,21,61)
 const sign=document.createElement('canvas');sign.width=768;sign.height=96
 const ctx=sign.getContext('2d');ctx.font='bold 78px Arial';ctx.fillStyle='#fff'
 ctx.textAlign='center';ctx.fillText('HỘP RỖNG',384,76)
 const tex=new T.CanvasTexture(sign);tex.colorSpace=T.SRGBColorSpace
 const label=new T.Mesh(new T.PlaneGeometry(476,59),new T.MeshBasicMaterial({map:tex,transparent:true}))
 label.rotation.x=Math.PI/2;label.position.set(284,-344,1240);desk.add(label)
 // Soft goods are visibly different from the kraft flight box.
 cube(goods,sky,0,0,52,202,148,104,23)
 cube(goods,0x242d70,0,0,42,205,151,10,5)
 cube(goods,0x919afb,0,0,101,172,119,9,4)
 cube(goods,cream,0,0,54,39,153,109,5)
 cube(goods,cream,-44,-23,106,58,57,3,1)
 for(let i=0;i<5;i++)cube(goods,ink,-63+i*8,-23,108,3,37,1,.3)
 cube(carton,kraft,0,0,3,300,250,6,1)
 const lids=[]
 for(const s of [-1,1]){
   cube(carton,kraft,0,s*123,100,300,4,200,1)
   for(const [z,h] of [[69,138],[176,48]])cube(carton,kraft,148*s,0,z,4,242,h,1)
   for(const side of [-1,1])cube(carton,kraft,148*s,72*side,145,4,98,14,1)
   const flap=group(carton);flap.position.set(s*148,0,194)
   cube(flap,0xd5a05a,0,0,62,3,242,124,1)
   lids.push([flap,'y',-s])
 }
 for(const s of [-1,1]){
   const flap=group(carton);flap.position.set(0,123*s,198)
   cube(flap,0xe0ae6c,0,0,61.5,296,3,123,1)
   lids.push([flap,'x',s])
 }
 const tape=cube(carton,edge,0,0,201,298,39,2,1)
 const arms=[]
 body(customer,shirt,[[0,827],[163,827],[171,858],[162,1160],[186,1270],[166,1340],[86,1375],[0,1375]])
 blob(customer,ink,0,0,803,159,108,103)
 blob(customer,skin,0,0,1384,62,65,83)
 blob(customer,skin,0,19,1515,105,112,138)
 blob(customer,0x332521,0,-13,1584,118,120,108)
 blob(customer,0x332521,0,-79,1492,100,56,97)
 blob(customer,skin,0,128,1502,19,21,20)
 for(const s of [-1,1]){
   blob(customer,ink,44*s,119,1528,8,6,10)
   blob(customer,skin,102*s,5,1500,17,20,25)
   cube(customer,ink,98*s,0,448,142,150,800,54)
   cube(customer,0x5b4036,98*s,39,51,129,245,94,40)
   cube(customer,cream,98*s,39,14,133,248,26,9)
   blob(customer,shirt,172*s,0,1280,72,74,74)
   arms.push({s,upper:stick(shirt,72,55,customer),fore:stick(skin,49,33,customer),
     joint:blob(customer,skin,0,0,0,52,52,52),palm:blob(customer,skin,0,0,0,33,48,32)})
 }
 let site=false,enabled=false,showGoods=false,showBox=false
 const axis=V(0,0,1)
 function pickup(clock,courier){
   const t=clock+24,e=(a,b)=>ease((t-a)/(b-a))
   const handover=e(2.7,4.4),released=e(4.5,5.4),walk=e(5.6,7.85)
   {
     const aside=e(6,9.5)
     customer.position.copy(courier.parked(-610-490*aside,623+825*aside,0))
     clientFoot.position.copy(customer.position);clientFoot.position.z=-1
     customer.rotation.z=courier.heading+Math.PI
   }
   for(const a of arms){
     const s=a.s,sh=V(173*s,0,1280)
     const palm=V(123*s,249+142*handover,1056).lerp(V(222*s,37,748),released)
     const elbow=joint(sh,palm,V(s*.42,-1,-.67),295,289)
     a.joint.position.copy(elbow);a.palm.position.copy(palm)
     a.upper(sh,elbow);a.fore(elbow,palm)
   }
   return {handover,walk}
 }
 function update(send,clock){
   enabled=send;site=send&&clock< -8
   showBox=send&&!site&&clock<packEnd
   showGoods=send&&clock<packStart+12.6
   display(true)
 }
 function display(on){
   desk.visible=foot.visible=enabled&&on&&!site
   customer.visible=clientFoot.visible=on&&site
   goods.visible=showGoods&&on
   carton.visible=showBox&&on
 }
 function bench(t,courier){
   const e=(a,b)=>ease((t-a)/(b-a)),walk=e(0,3.4),move=e(4.55,5.68),back=e(18.9,22.15)
   const a=courier.point(-472,-673,0)
   const p=a.lerp(V(602,-1025,0),walk).lerp(V(395,-991,0),move).lerp(V(1514,-948,0),back)
   const rot=(courier.angle+.24)*(1-walk)+.25*move-.56*e(7.6,8.75)+.61*e(9.5,11.3)-.30*e(17.85,18.8)
      -1.13*(e(18.8,19.66)-e(20.75,22.15))
   const gait=Math.sin(Math.PI*walk)+.48*Math.sin(Math.PI*move)+Math.sin(Math.PI*back)
   return {p,rot,gait,travel:walk*3.62+move*.5+back*2.4}
 }
 function fold(t){
   for(let i=0;i<4;i++){
     const [hinge,axis,sign]=lids[i]
     hinge.rotation[axis]=sign*Math.PI/2*ease((t-12.6-i*1.1)/1.02)
   }
   const progress=ease((t-17.2)/1.15)
   tape.visible=progress>0;tape.scale.x=progress;tape.position.x=-149+149*progress
 }
 function pack(t,rig,hip){
   const e=(a,b)=>ease((t-a)/(b-a))
   const world=v=>v.applyAxisAngle(axis,rig.rotation.z).add(rig.position)
   const local=v=>v.clone().sub(rig.position).applyAxisAngle(axis,-rig.rotation.z)
   const rest=V(543,-580,base),into=e(9.65,11.03),up=e(8.93,9.65)-e(11.04,12.3)
   const place=e(3.25,4.38),slide=e(6,7.56),raise=e(18.48,19.46)
   goods.position.copy(world(V(0,330,hip+56))).lerp(rest,place)
   goods.position.x-=297*into;goods.position.z+=397*up+8*into
   goods.rotation.z=rig.rotation.z*(1-place)
   carton.position.set(246,-156-420*slide,base)
   carton.position.lerp(world(V(0,330,hip+56)),raise)
   carton.rotation.z=rig.rotation.z*raise
   fold(t)
   const held=1-e(4.38,4.94)+e(8.18,8.93)-e(12.16,12.65)
   const pull=e(5.08,6)-e(7.58,8.18)
   return (hand,s)=>{
     const touch=V(s*117,0,47).applyAxisAngle(axis,goods.rotation.z).add(goods.position)
     hand.lerp(local(touch),held)
     hand.lerp(local(V(s*103,-124,171).add(carton.position)),pull)
     for(let i=0;i<4;i++){
       if(s!==(i%2?1:-1))continue
       const start=12.6+i*1.1,alpha=e(start-.39,start)-e(start+1.02,start+1.49)
       const hinge=lids[i][0]
       const finger=V(0,0,100).applyQuaternion(hinge.quaternion).add(hinge.position).add(carton.position)
       hand.lerp(local(finger),alpha)
     }
     if(s===1)hand.lerp(local(V(97+298*e(17.2,18.35),-576,1060)),e(16.96,17.22)-e(18.35,18.75))
     hand.lerp(local(V(161*s,-29,64).applyAxisAngle(axis,carton.rotation.z).add(carton.position)),e(18.1,18.79))
   }
 }
 return {update,display,pickup,bench,pack,goods,carton,fold}
}

