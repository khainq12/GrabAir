import {packingKit,packStart,packEnd} from './packing.js'
import {courierKit,departure} from './courier.js'
import sendQR from './send-qr.json'
import qr from './pickup-qr.json'
import {RoundedBoxGeometry} from 'three/addons/geometries/RoundedBoxGeometry.js'
export const mountPickup=({T,scene,shadow,parcel,ease,V})=>{
 const group=p=>{const g=new T.Group();p.add(g);return g},rig=group(scene),torso=group(rig),head=group(torso),phone=group(rig),ui=group(scene)
 const fabric=0x15786f,deep=0x1e3042,skin=0xd7976e,hair=0x242328,white=0xede9df,shoes=0x29353d;
 const add=(p,g,col,x,y,z)=>{const o=new T.Mesh(g,new T.MeshStandardMaterial({color:col,roughness:.81}));o.position.set(x,y,z);p.add(o);return o}
 const blob=(p,c,x,y,z,w,d,h)=>{const o=add(p,new T.SphereGeometry(1,22,16),c,x,y,z);o.scale.set(w,d,h);return o}
 const cube=(p,c,x,y,z,w,d,h,r=4)=>add(p,new RoundedBoxGeometry(w,d,h,3,r),c,x,y,z)
 const radial=shadow(760,570,0,0,.3)
 function body(p,col,rows){
  const geo=new T.LatheGeometry(rows.map(([a,z])=>new T.Vector2(a,z)),36)
  geo.rotateX(Math.PI/2);const o=add(p,geo,col,0,0,0);o.scale.y=.67;return o
 }
 const casual=group(torso)
 body(casual,fabric,[[0,-56],[153,-56],[165,-28],[148,90],[153,180],[180,360],[180,422],[168,456],[91,493],[0,495]])
 body(casual,0x0e655f,[[164,-30],[166,-20],[164,0]])
 const hips=blob(torso,deep,0,0,-5,163,106,115)
 blob(torso,skin,0,0,497,65,60,87)
 blob(casual,0x0b6459,0,-39,462,138,105,64)
 for(const s of [-1,1])cube(casual,0x135952,s*130,-69,329,36,23,217,10)
 cube(casual,0x303f51,0,-135,248,263,135,358,54)
 cube(casual,0x435369,0,-195,215,219,68,179,31)
 cube(casual,0xd99f4a,0,-230,237,51,6,25,3)
 cube(casual,0x293745,0,-228,269,182,5,6,2)
 head.position.set(0,2,553)
 blob(head,skin,0,13,77,101,104,131);blob(head,skin,0,106,56,21,23,26)
 blob(head,hair,0,-20,123,113,111,117);blob(head,hair,0,-54,61,104,72,77)
 for(const s of [-1,1]){
  blob(head,skin,s*98,7,61,18,19,29)
  blob(head,hair,s*41,107,78,7,5,10)
  blob(head,hair,s*40,101,102,22,6,5)
  blob(head,hair,s*90,5,123,20,51,51)
 }
 blob(head,hair,-26,51,172,91,67,56).rotation.y=.26
 blob(head,hair,53,50,166,53,55,52)
 const courier=courierKit({T,scene,torso,head,group,add,cube,blob,body,shadow,ease,V})
 const up=V(0,1,0),axis=V(0,0,1)
 const sleeves=[],cuffs=[]
 function stick(col,r1,r2,parent=rig){
  const o=add(parent,new T.CylinderGeometry(r2,r1,1,20),col,0,0,0)
  if(col===fabric)sleeves.push(o)
  if(col===0x0f5e58)cuffs.push(o)
  return (x,y)=>{o.position.lerpVectors(x,y,.5);const v=y.clone().sub(x);o.scale.y=v.length();o.quaternion.setFromUnitVectors(up,v.normalize())}
 }
 function joint(a,b,d,l1,l2){
   const r=b.clone().sub(a),len=Math.min(l1+l2-.01,Math.max(0.01,r.length()));r.normalize()
   d.addScaledVector(r,-r.dot(d)).normalize()
   const f=(len*len+l1*l1-l2*l2)/(2*len)
   return a.clone().addScaledVector(r,f).addScaledVector(d,Math.sqrt(Math.max(0,l1*l1-f*f)))
 }
 const pack=packingKit({T,scene,group,cube,blob,body,shadow,ease,V,stick,joint})
 const legs=[],arms=[]
 for(const s of [-1,1]){
  const foot=group(rig)
  cube(foot,white,0,47,16,103,254,29,13)
  cube(foot,shoes,0,41,50,100,228,65,30)
  cube(foot,0xdce2db,0,75,77,77,61,14,6)
  legs.push({s,foot,thigh:stick(deep,80,62),shin:stick(deep,63,46),knee:blob(rig,deep,0,0,0,63,62,63)})
  arms.push({s,palm:blob(rig,skin,0,0,0,34,45,48),shoulder:blob(rig,fabric,0,0,0,70,70,70),elbow:blob(rig,fabric,0,0,0,53,53,53),sleeve:stick(fabric,70,52),fore:stick(fabric,54,34),wrist:stick(0x0f5e58,37,37)})
 }
 cube(phone,0x152229,0,0,0,81,13,157,6)
 cube(phone,0x363e4c,-22,7,55,26,5,31,3)
 blob(phone,0x090e19,-22,10,55,9,3,9)
 function screen(p,x,y,z,w,h,kind){
  const c=document.createElement('canvas');c.width=kind==='phone'?336:640;c.height=kind==='phone'?672:352;
  const ctx=c.getContext('2d'),map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;
  const o=new T.Mesh(new T.PlaneGeometry(w,h),new T.MeshBasicMaterial({map}));o.rotation.x=Math.PI/2;o.position.set(x,y,z);p.add(o);
  let last=''
  return (phase)=>{
   if(phase===last)return;last=phase
   const W=c.width,H=c.height
   ctx.fillStyle=phase==='pass'?'#00785b':'#eef4f1';ctx.fillRect(0,0,W,H)
   const drawQR=(x,y,s)=>{ctx.fillStyle='#fff';ctx.fillRect(x,y,s,s);ctx.fillStyle='#142626';const data=phase==='send'?sendQR:qr;const u=s/data.length;data.forEach((r,i)=>r.forEach((v,j)=>{if(v)ctx.fillRect(x+j*u,y+i*u,Math.ceil(u),Math.ceil(u))}))}
   if(kind==='phone'){
    if(phase==='pass'){
     ctx.strokeStyle='white';ctx.lineWidth=22;ctx.beginPath();ctx.moveTo(80,310);ctx.lineTo(143,373);ctx.lineTo(259,228);ctx.stroke()
     ctx.fillStyle='white';ctx.font='bold 67px Arial';ctx.textAlign='center';ctx.fillText('B2',168,493)
    }else{
     if(phase==='send'){ctx.fillStyle='#fff';ctx.fillRect(0,0,336,672);drawQR(8.5,176.5,319)}else drawQR(27,194,282);ctx.fillStyle='#006852';ctx.font='bold 45px Arial';ctx.textAlign='center';ctx.fillText('GrabAir',168,109)

    }
   }else if(['weight','over','return','end'].includes(phase)){
     const over=phase==='over'||phase==='return'
     ctx.fillStyle=over?'#bd2e14':'#1b3442';ctx.fillRect(0,0,W,H)
     ctx.fillStyle='white';ctx.textAlign='center'
     ctx.font='bold 64px Arial';ctx.fillText(phase==='over'?'QUÁ TẢI':phase==='return'?'LẤY LẠI':phase==='weight'?'ĐANG CÂN':'ĐÃ TRẢ',458,110,336)
     ctx.font='bold 122px Arial';ctx.fillText(phase==='over'?'3,20 kg':'B2',458,265,334)
   }else if(phase==='pass'){
     ctx.fillStyle='white';ctx.textAlign='center';ctx.font='bold 90px Arial';ctx.fillText('Ngăn',320,118);ctx.font='bold 180px Arial';ctx.fillText('B2',320,295)
   }else{
     ctx.fillStyle='#172c36';ctx.fillRect(0,0,640,352);
     ctx.strokeStyle='#8cf7cd';ctx.lineWidth=9;ctx.strokeRect(42,58,219,218);ctx.fillStyle='#ff524a';ctx.fillRect(26,167,251,9);ctx.fillStyle='#ffffff';ctx.font='bold 67px Arial';ctx.fillText('GrabAir',347,138);ctx.font='bold 53px Arial';ctx.fillText('Đưa mã QR',314,222)
   }
   map.needsUpdate=true
  }
 }
 const kiosk=screen(ui,1300,-301,968.5,155,87,'qr'),phoneScreen=screen(phone,0,-7,0,71,142,'phone')
  // Reader in the left field of the terminal. The optical centre looks out of the cabinet (-Y).
 const lens=group(ui)
 cube(lens,0x1e292f,1259,-313,968.5,65,25,64,8)
 const ring=cube(lens,0xadebec,1259,-326,968.5,56,3,56,6)
 const lensColour=ring.material=new T.MeshBasicMaterial({color:0xeaffff})
 cube(lens,0x10191c,1259,-328,968.5,45,3,45,6)
 blob(lens,0x3b5157,1259,-331,968.5,16,4,16)
 blob(lens,0x091320,1259,-333,968.5,12,3,12)
 const light=group(lens)
 light.name='scanGuide'
 const led=(w,d,h,opacity)=>{const o=cube(light,0xfa3e33,1259,-405,0,w,d,h,1);o.material=new T.MeshBasicMaterial({color:0xff3521,opacity,transparent:true,depthWrite:false});return o}
 led(13,141,4,.93);led(45,141,10,.25)
 const digits=group(phone)
 for(let i=0;i<3;i++)blob(digits,skin,29,0,-48-i*10,16,12,6.2)
 blob(digits,skin,-30,-5,-48,10,9,19).rotation.y=.44


 const glow=cube(ui,0x00ac80,1750,-301.6,878.5,65,2.5,27,1)
 let active=false,live=false
 function actor(local,send,at,weighing=false,clock=at){
   const pickup=send&&clock< -8,unpacked=send&&clock<packStart
   const work=send&&clock>=packStart&&clock<packEnd,task=clock-packStart
   const origin=clock+24,shop=departure(true),shopAt=shop.mount+origin-11.18
   pack.update(send,clock)
   const schedule=departure(weighing),elapsed=at-schedule.leave
   const leaving=send&&elapsed>=0,returnBox=leaving&&weighing
   courier.update(send,pickup?shopAt:at,pickup?shop:schedule);casual.visible=!send
   const exchange=pickup?pack.pickup(clock,courier):null
   hips.scale.set(send?155:163,send?99:106,115)
   for(const arm of arms){
     arm.shoulder.material.color.setHex(send?courier.green:fabric)
     arm.elbow.material.color.setHex(send?courier.green:fabric)
   }
   for(const part of sleeves)part.material.color.setHex(send?courier.green:fabric)
   for(const part of cuffs)part.material.color.setHex(send?0xeef9e6:0x0f5e58)
   const waiting=send&&at>=24.6
   if(waiting)local=13.6
   const t=waiting?8.4+(weighing?Math.min(9.2,Math.max(0,at-39.25)):0):send?22-local:local
   const E=(a,b)=>ease((t-a)/(b-a)),r=E(.1,4.85),scan=send?0:E(4.3,6.15)-E(7.8,8.65),walk=E(8.4,11.18),lean=E(10.8,12.5)-E(14.1,16.4),back=E(14.2,16.6),turn=E(17.75,19.35),exit=E(18.9,23.3)
   active=send?at<=schedule.finish:t>=0
   live=!pickup&&(send||t>=0)
   rig.visible=radial.visible=active
   ui.visible=live;glow.visible=send?at>=11.15&&at<13.18:t>7&&t<9.88
   const pulse=(a,b)=>ease((at-a)/(b-a)), load=send?pulse(3.45,4.9)-pulse(13.75,15.16):0
   const liftPhone=send?pulse(5.5,7.12)-pulse(12.5,13.4):0, extend=send?pulse(7.1,8.8)-pulse(12.32,13.17):0
   const release=send?pulse(4.72,5.6)-pulse(13.2,14.42):0, near=send?pulse(.25,4.2)-pulse(12.54,15.2):0
   const reading=send&&at>=8.8&&at<11.15, unlock=send&&at>=11.15&&at<13.25
   lens.visible=send
   lensColour.color.setHex(unlock?0x06ffaa:reading?0xff3c27:0xecf9ff)
   light.visible=reading
   if(reading)light.position.z=936+65*((at-8.8)/2.35)
   phone.children[0].material.color.setHex(send?0xf19923:0x152229)
   digits.visible=send

   const state=weighing&&at>=24.5?(at<32.5?"weight":at<39?"over":at<47.65?"return":"end"):(send?at>=11.15:t>7.07)?'pass':'read';kiosk(state);phoneScreen(send&&state==='read'?'send':state)
   if(weighing&&at>=24.5){
     const warning=at>=32.5&&at<47.65
     lensColour.color.setHex(warning?0xff3d22:0xffcf69)
     glow.visible=warning&&at<39
     glow.material.color.setHex(0xff3019)
     glow.material.emissive.setHex(0xd61e0b)
   }else{glow.material.color.setHex(0x00ac80);glow.material.emissive.setHex(0)}
   if(!active)return;
   const strideWindow=(a,b)=>Math.sin(Math.PI*Math.min(1,Math.max(0,(t-a)/(b-a))))
   let x=1490+240*walk+1490*(1-r)+1390*exit,y=-925+131*walk-369*back-1180*(1-r)-1100*exit
   let rot=.84*(1-r)-2.28*turn
   let travel=r*3.8+walk*1.43+back*.91+turn*.74+exit*3.25
   let stride=strideWindow(.1,4.85)+strideWindow(8.4,11.18)+strideWindow(14.2,16.6)+strideWindow(17.75,19.35)+strideWindow(18.9,23.3)
   if(send){
     const arrival=ease(local/4.2)
     x=1730+1490*(1-arrival)-216*near
     y=-794-369*back-1140*(1-arrival)-315*(1-walk)+215*near
     rot=.87*(1-arrival)
     travel=arrival*3.26+(1-back)*.76+(1-walk)*1.21
     travel+=1.1*(1-near)*pulse(12.54,15.2)
     stride=.65*Math.sin(Math.PI*pulse(12.54,15.2))+strideWindow(17.8,22)+strideWindow(14.2,16.6)+strideWindow(8.4,11.18)+strideWindow(4.8,8.85)
   }
   if(waiting){
     stride=strideWindow(8.4,11.18)+strideWindow(14.2,16.6)+strideWindow(17.75,19.35)+strideWindow(18.9,23.3)
     travel=walk*1.25+back*.82+turn*.72+exit*3.75
   }
   // Bring the left foot down, clear the step-through frame, then turn to the parcel.
   // Reuse the parked poses for mounting. Only the rejected parcel travels back.
   const arriving=send&&at<4.2,byBike=arriving||leaving
   const pose=pickup?Math.min(-.28,7.72-origin):leaving?Math.min(weighing?-.28:-3.46,-3.46+schedule.mount-at):at
   const bikeEase=(a,b)=>ease((pose-a)/(b-a))
   const plant=bikeEase(-5.91,-5.22),rise=bikeEase(-4.94,-4.28)
   const off=bikeEase(-4.8,-3.46),toRack=bikeEase(-3.34,-1.85),face=bikeEase(-3.25,-1.72)
   const take=bikeEase(-1.72,-1.1),liftOff=bikeEase(-1.1,-.28),pivot=bikeEase(-.26,1.15),approach=bikeEase(.83,4.2)
   const rider=send?1-rise:0,reachBar=send?1-bikeEase(-4.69,-3.59):0
   if(byBike){
     const shift=bikeEase(-4.82,-4.16)
     const p=courier.point(-165*shift-346*off+165*toRack-126*liftOff,-124-549*toRack,0)
     rot=courier.angle-Math.PI/2*(face-pivot)+.24*pivot-(courier.angle+.24)*bikeEase(3.07,4.2)
     stride=.62*Math.sin(Math.PI*toRack)+.43*Math.sin(Math.PI*pivot)+Math.sin(Math.PI*approach)
     travel=toRack*1.2+pivot*.75+approach*3.53
     if(pickup){
       const {walk}=exchange
       p.lerp(courier.parked(-610,-180,0),1-walk)
       rot=courier.angle-Math.PI/2*face*walk
       stride+=.68*Math.sin(Math.PI*walk);travel=walk*1.04-toRack*1.2
     }else if(work){
       const path=pack.bench(task,courier)
       p.copy(path.p);rot=path.rot;stride=path.gait;travel=path.travel
     }else if(arriving&&at>=3.3){
       p.set(1514,-948,0);rot=0;stride=0;travel=0
     }else if(arriving)p.lerp(V(1514,-948,0),0)
     else{
       const out=ease((elapsed-.48)/(weighing?3.39:2.97)),turn=ease(elapsed/1.13)
       const dock=ease((elapsed-(weighing?3:2.84))/(weighing?1.15:1.21))
       // Walk past the left handlebar before turning towards the carrier or seat.
       const bow=185*Math.sin(Math.PI*out)
       p.lerp(V(x,y,0),1-out)
       p.x-=bow*Math.cos(courier.angle);p.y-=bow*Math.sin(courier.angle)
       rot=-2.54*turn*(1-dock)+rot*dock
       stride+=.45*Math.sin(Math.PI*turn)+Math.sin(Math.PI*out)+.44*Math.sin(Math.PI*dock)
       travel=-toRack*1.2+turn*.48+out*(weighing?3.17:2.36)+dock*.51
     }
     x=p.x;y=p.y
   }
   const phase=travel*Math.PI*2
   rig.position.set(x,y,0);rig.rotation.z=rot;radial.position.set(x,y,-1)
   const swing=send?()=>0:strideWindow

   const step=175*stride*Math.sin(phase),hip=901-173*lean-20*rider+53*(rise-off)+(weighing?35*(pulse(24.1,25.13)-pulse(39.25,40.65)):0)+13*Math.abs(Math.sin(phase))*stride
   torso.position.set(0,-25-25*lean,hip);torso.rotation.x=-.07-.53*lean-.085*scan-.155*rider-.09*(take-liftOff)
   head.rotation.x=-.13-.35*scan+.14*lean-.19*walk+.27*back;head.rotation.z=-.2*scan+.36*liftPhone;head.rotation.x-=.48*liftPhone
   if(byBike){head.rotation.x=-.07-.36*(face-pivot);head.rotation.z=-.25*(off-face)+.18*(liftOff-pivot)}
   if(pickup&&origin<8)head.rotation.x=-.17
   if(work){
     head.rotation.x=-.12-.49*ease((task-2.8)/1.08)*(1-ease((task-18.5)/1.16))
     torso.rotation.x-=.25*(ease((task-4.9)/1.2)-ease((task-6.25)/1.38))+.11*(ease((task-8.3)/1)-ease((task-17.7)/1))
   }
   if(waiting&&!leaving){head.rotation.z+=.43*(1-walk);head.rotation.x+=.042*Math.sin(at*1.73)*(1-walk)}
   for(const q of legs){
    const s=q.s,stepF=s*step,ankle=V(s*107,(1-swing(8.4,11.18))*stepF+lean*s*32,85+62*Math.max(0,s*Math.cos(phase))*stride)
    ankle.x+=stepF*.68*swing(8.4,11.18)
    if(byBike&&pose< -3.46){
      const right=s===1,upStep=Math.sin(Math.PI*off)
      const footX=right?174-578*off:-155-133*plant-330*off
      const footY=right?116+22*upStep-240*bikeEase(-3.99,-3.46):116-147*plant-93*off
      const footZ=right?388+56*upStep-303*bikeEase(-3.97,-3.46):388-303*plant
      ankle.copy(courier.point(footX,footY,footZ)).sub(rig.position).applyAxisAngle(axis,-rot)
    }
    const thigh=V(s*96,-27-34*lean,hip-27)
    const knee=joint(thigh,ankle,V(s*(.15+.32*lean),1,0),422,416)
    q.foot.position.copy(ankle).z-=85;q.foot.rotation.z=-s*.09
    q.thigh(thigh,knee);q.shin(knee,ankle);q.knee.position.copy(knee)
   }
   const lift=E(12.65,13.32),pull=E(13.23,14.97),reach=E(10.52,12.45),carry=E(14.6,15.96)
   let box=V(1750-x,-y-490*pull,744+19*lift)
   box.lerp(V(126*load,330-95*load,hip+56+48*load),carry)
   if(arriving||returnBox){
     const rack=courier.point(0,-673,859).sub(rig.position).applyAxisAngle(axis,-rot)
     box.copy(rack).lerp(V(0,330,hip+56),liftOff)
     if(returnBox)box.z+=63*Math.sin(Math.PI*liftOff)
   }
   if(send&&clock<packStart){
     pack.carton.position.set(246,-156,830);pack.carton.rotation.z=0;pack.fold(0)
   }
   const benchHands=work?pack.pack(task,rig,hip):null
   if(unpacked){
     if(pickup&&origin<8){
       const offered=courier.parked(-610,374-142*exchange.handover,1009)
       box.lerp(offered.sub(rig.position).applyAxisAngle(axis,-rot),1-ease((origin-4.48)/1.05))
     }
     pack.goods.position.copy(box).applyAxisAngle(axis,rot).add(rig.position)
     pack.goods.rotation.z=pose< -1.1?courier.angle-Math.PI/2:rot
   }
   if(work||unpacked)parcel.visible=false
   else if(t>=10.6){
    parcel.position.copy(box).applyAxisAngle(V(0,0,1),rot).add(rig.position)
    parcel.rotation.z=(arriving||returnBox)&&pose< -1.1?courier.angle-Math.PI/2:rot;parcel.visible=true
   }
   phone.visible=send?at>=5.45&&at<=13.35:t>4.26&&t<8.72;
   for(const q of arms){
    const s=q.s,sh=V(s*173,0,421).applyAxisAngle(V(1,0,0),torso.rotation.x).add(torso.position)
    const hand=V(s*230,15-s*step*.85,hip-151+Math.abs(step*.31))
    if(s===-1){
     hand.lerp(V(-175,441,911),scan)
     phone.position.copy(hand).add(V(-15,32,72));phone.rotation.x=-.19;phone.rotation.z=Math.PI
    }
    const pick=V(s*(100+61*pull),-141+112*pull,163-99*pull).add(box)
    if(work)benchHands(hand,s)
    else if(unpacked){
      const grab=pickup?take*ease((origin-3.22)/1.15):take
      const touch=V(s*116,-10,47).applyAxisAngle(axis,pack.goods.rotation.z-rot).add(box)
      hand.lerp(touch,grab)
    }else hand.lerp(pick,arriving||returnBox?take:reach)
    if(reachBar){
      const bar=courier.grip(s).sub(rig.position).applyAxisAngle(axis,-rot)
      hand.lerp(bar,reachBar)
    }
    if(send&&s===1)hand.lerp(V(91,294,box.z-24),load)
    if(send&&s===-1){
     const pocket=V(-236,6,hip-60),watch=V(-302,261,1220),present=V(-255,466,968.5)
     const center=pocket.clone().lerp(watch,liftPhone).lerp(present,extend)
     const twist=ease((extend-.1)/.85)
     phone.rotation.set(-.45*liftPhone*(1-extend),0,-.48-(Math.PI-.48)*twist)
     phone.position.copy(center)
     const handle=V(-12,27,-69).applyQuaternion(phone.quaternion).add(center)
     hand.lerp(handle,release)
    }
    const elbow=joint(sh,hand,V(.46*s,-1,-.62),302,305)
    q.palm.scale.set(34,45,48);if(send&&s===-1&&phone.visible)q.palm.scale.set(27,24,27);q.palm.position.copy(hand);q.shoulder.position.copy(sh);q.elbow.position.copy(elbow)
    q.sleeve(sh,elbow);q.fore(elbow,hand);q.wrist(elbow.clone().lerp(hand,.71),elbow.clone().lerp(hand,.81))
   }
 }

 function display(on){pack.display(on);courier.display(on);rig.visible=radial.visible=active&&on; ui.visible=live&&on}
 return {actor,display,packingState:()=>({goods:pack.goods.position.toArray(),box:pack.carton.position.toArray()})}
}
