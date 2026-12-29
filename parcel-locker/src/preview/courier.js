// Time from the start of the walk to the locker, in seconds.
export function departure(over){
 const leave=over?49.2:33
 const mount=leave+(over?7.33:4.05),ride=mount+2.45,finish=ride+4.3
 return {leave,mount,ride,finish}
}

// Local +Y is forward. The rider, scooter and parcel share a millimetre frame.
export function courierKit({T,scene,torso,head,group,add,cube,blob,body,shadow,ease,V}){
 const tau=2*Math.PI,axis=V(0,0,1)
 const green=0x00a950,forest=0x006c3b,light=0xf1fff5,yellow=0xffc617,blue=0x092753
 const aqua=0x00c8c3,teal=0x009c9a,rubber=0x20272e,trim=0x111c22,metal=0xa3b3ba
 const jacket=group(torso),lid=group(head),bike=group(scene)
 const contact=shadow(820,2470,0,0,-.8,.36)
 // Render lettering on the curved shell instead of floating labels.
 function lettering(p,text,ink,z,w,h,rx,ry,yaw=0,wrap=false){
   const c=document.createElement('canvas');c.width=768;c.height=256
   const ctx=c.getContext('2d')
   ctx.fillStyle=ink;ctx.font='900 224px Arial';ctx.textAlign='center';ctx.textBaseline='middle'
   const m=ctx.measureText(text)
   ctx.translate(384,128);ctx.scale(724/m.width,220/(m.actualBoundingBoxAscent+m.actualBoundingBoxDescent))
   const y=(m.actualBoundingBoxAscent-m.actualBoundingBoxDescent)/2
   ctx.fillText(text,0,y)
   if(text==='Grab'){
     ctx.lineJoin='round';ctx.strokeStyle=ink;ctx.lineWidth=10;ctx.strokeText(text,0,y)
     ctx.globalCompositeOperation='destination-out';ctx.lineWidth=5;ctx.strokeText(text,0,y)
   }
   const map=new T.CanvasTexture(c);map.colorSpace=T.SRGBColorSpace;map.anisotropy=4
   const geom=new T.PlaneGeometry(w,h,36,1),pos=geom.attributes.position
   geom.rotateX(Math.PI/2)
   if(wrap)for(let i=0;i<pos.count;i++){
     const a=pos.getX(i)/rx
     pos.setXYZ(i,rx*Math.sin(a),-ry*Math.cos(a),pos.getZ(i))
   }
   const mesh=new T.Mesh(geom,new T.MeshBasicMaterial({map,transparent:true,depthWrite:false}))
   mesh.rotation.z=yaw;mesh.position.set(0,0,z);p.add(mesh);return mesh
 }
 body(jacket,green,[[0,-56],[158,-56],[171,-28],[170,0],[151,90],[153,180],[180,330],[180,423],[168,456],[91,493],[0,495]])
 body(jacket,forest,[[170,-32],[173,-25],[172,-6],[169,0]])
 body(jacket,forest,[[0,464],[104,463],[89,511],[0,514]])
 body(jacket,light,[[179,325],[182,339],[182,349],[180,351]])
 body(jacket,light,[[153,65],[158,67],[155,82],[151,84]])
 cube(jacket,forest,0,113,251,9,17,397,4)
 lettering(jacket,'Grab','#ffffff',249,267,87,181,123,-.05,true)
 lettering(jacket,'Grab','#ffffff',386,115,35,184,124,Math.PI-.47,true)
 const shell=body(lid,yellow,[[0,92],[132,92],[139,114],[139,179],[130,211],[110,241],[81,262],[48,272],[0,278]])
 shell.scale.y=1.08
 body(lid,blue,[[125,90],[137,89],[138,103],[134,106]]).scale.y=1.08
 blob(lid,blue,0,116,113,128,83,11)
 for(const side of [-1,1]){
   cube(lid,trim,side*102,31,42,11,18,112,5).rotation.x=.24
   blob(lid,blue,side*127,14,105,14,18,18)
   lettering(lid,'be','#092753',154,124,76,151,142,side*Math.PI/2,true)
 }
 cube(lid,blue,0,-150,123,59,4,12,2)
 function rod(p,c,a,b,r){
   const v=b.clone().sub(a),o=add(p,new T.CylinderGeometry(r,r,v.length(),14),c,0,0,0)
   o.quaternion.setFromUnitVectors(V(0,1,0),v.normalize());o.position.lerpVectors(a,b,.5)
   return o
 }
 function rim(p,c,rad,tube){
   const t=add(p,new T.TorusGeometry(rad,tube,12,48),c,0,0,0);t.rotation.y=Math.PI/2;return t
 }
 const rollers=[],fork=group(bike),bars=group(bike)
 fork.position.y=612;bars.position.y=401
 for(const s of [-1,1]){
   const wheel=group(s>0?fork:bike);wheel.position.set(0,s>0?0:-612,254);rollers.push(wheel)
   rim(wheel,rubber,208,46);rim(wheel,metal,163,11);rim(wheel,trim,151,9)
   for(let i=0;i<6;i++){
     const a=tau*i/6
     rod(wheel,0x58646b,V(0,0,0),V(0,155*Math.sin(a),155*Math.cos(a)),13)
   }
   rod(wheel,metal,V(-66,0,0),V(66,0,0),s<0?105:62)
   rod(wheel,trim,V(-74,0,0),V(74,0,0),31)
   const wing=add(s>0?fork:bike,new T.TorusGeometry(280,28,10,48,2.25),s>0?aqua:trim,0,s>0?0:-612,254)
   wing.rotation.set(0,Math.PI/2,Math.PI-1.125);wing.scale.z=2.1
   rod(fork,metal,V(s*79,0,253),V(s*79,-129,698),20)
   rod(fork,rubber,V(s*79,-77,500),V(s*79,-174,799),29)
   rod(bike,rubber,V(s*85,-615,250),V(s*85,-98,365),35)
   rod(bike,metal,V(s*90,-640,275),V(s*90,-468,581),20)
   rod(bike,trim,V(s*90,-605,330),V(s*90,-514,516),30)
 }
 cube(bike,trim,0,41,237,341,751,101,39)
 cube(bike,aqua,0,41,255,352,746,42,19)
 cube(bike,rubber,0,81,289,335,637,38,18)
 cube(bike,teal,0,-242,432,348,359,360,83)
 cube(bike,aqua,0,-385,615,383,796,210,87).rotation.x=-.08
 cube(bike,trim,0,-332,738,370,698,111,53).rotation.x=-.061
 cube(bike,0xd52a21,0,-769,679,238,42,52,16)
 cube(bike,light,0,-782,564,174,14,113,8).rotation.x=.2
 for(const side of [-1,1]){
   const tag=lettering(bike,'XANH SM','#ffffff',614,453,83,0,0,side*Math.PI/2)
   tag.position.set(side*193,-361,611);tag.rotateY(.08*side)
   rod(bike,metal,V(side*141,-526,699),V(side*141,-687,847),15)
   rod(bike,metal,V(side*141,-793,699),V(side*141,-787,847),15)
 }
 // Open rear carrier, with the two sides unobstructed for the hands.
 cube(bike,trim,0,-673,842,386,385,34,12)
 for(const i of [-1,1])cube(bike,metal,0,-673+i*169,885,367,17,76,7)
 cube(bike,aqua,0,423,522,358,128,571,61).rotation.x=-.13
 cube(bike,teal,0,469,730,381,222,389,93).rotation.x=.18
 cube(bike,aqua,0,500,750,389,203,317,96).rotation.x=.17
 cube(bike,trim,0,433,917,144,137,220,43)
 rod(bars,trim,V(-321,0,998),V(321,0,998),20)
 cube(bars,aqua,0,45,1020,386,230,152,68)
 cube(bars,trim,0,154,1018,255,49,109,21)
 cube(bars,0xfffbe1,0,179,1020,221,23,81,11)
 for(const side of [-1,1]){
   rod(bars,rubber,V(side*203,0,998),V(side*325,0,998),25)
   rod(bars,trim,V(side*169,50,1061),V(side*288,95,1241),9)
   blob(bars,trim,side*305,95,1251,72,28,46)
   blob(bars,metal,side*305,84,1252,63,23,39)
   cube(bars,0xffad32,side*162,125,1021,46,42,40,16)
 }
 const stand=group(bike);stand.position.set(-100,-200,220)
 rod(stand,trim,V(0,0,0),V(-82,-58,-214),12)
 cube(stand,trim,-82,-58,-211,80,54,14,6)
 const view=Math.PI/2-.85,angle=view-.29
 bike.rotation.z=contact.rotation.z=angle
 const anchor=V(1440,-274,0).add(V(65,-2120,0).applyAxisAngle(axis,view))
 // Follow a forward arc around the locker, then straighten. Integrating the
 // rear axle by distance makes pause, reverse seeking and playback agree.
 const rear=V(0,-612,0).applyAxisAngle(axis,angle).add(anchor)
 const radius=1480, arc=2000, steer=Math.atan(1224/radius)
 function update(send,at,schedule){
   jacket.visible=lid.visible=send
   const drive=Math.max(0,Math.min(1,(-5.46-at)/2.54)),dist=2440*drive**1.65
   const {mount,ride,finish}=schedule
   const u=Math.min(1,Math.max(0,(at-ride)/(finish-ride)))
   const distance=8100*u**1.65,curve=Math.min(distance,arc),yaw=angle+curve/radius
   const steering=steer*ease((at-ride+.56)/.56)*(1-ease((distance-arc+230)/460))
   bike.rotation.z=contact.rotation.z=yaw
   fork.rotation.z=bars.rotation.z=steering
   bike.position.copy(rear)
   bike.position.x+=radius*(Math.cos(yaw)-Math.cos(angle))
   bike.position.y+=radius*(Math.sin(yaw)-Math.sin(angle))
   bike.position.add(V(0,612+distance-curve-dist,0).applyAxisAngle(axis,yaw))
   contact.position.set(bike.position.x,bike.position.y,-.8)
   rollers[0].rotation.x=(dist-distance)/254
   rollers[1].rotation.x=(dist-distance-curve*(1/Math.cos(steer)-1))/254
   stand.rotation.x=-1.31*(1-ease((at+4.94)/.58)+ease((at-mount-.9)/.58))
   bike.userData.approach=send&&at>=-8&&at<=finish
   display(true)
 }
 function display(on){bike.visible=contact.visible=on&&bike.userData.approach===true}
 const point=(x,y,z)=>V(x,y,z).applyAxisAngle(axis,bike.rotation.z).add(bike.position)
 const grip=s=>point(s*265*Math.cos(bars.rotation.z),401+s*265*Math.sin(bars.rotation.z),998)
 const parked=(x,y,z)=>V(x,y,z).applyAxisAngle(axis,angle).add(anchor)
 return {green,update,display,point,grip,parked,heading:angle,get angle(){return bike.rotation.z}}
}
