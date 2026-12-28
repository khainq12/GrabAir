import { coordinates } from './motion.js'
import { el, renderer, scene, cam, orbit, ease, mix, animation, racks, bases, shade, skids, parcel, aircraft, setDoors, clamps } from './station.js'

let loader,receiver
function tracks(){
 loader=animation(el('source').value,'dispatch')
 receiver=animation(el('target').value,'receive')
}
tracks()
const end=96
let clock=0,play=false,frame,prior,cameraMode='follow',viewWidth=1000
const keys=[
 [0,-1300,0,1550,2130,.41,.28],[5,-1300,0,1530,2180,.41,.28],
 [7,-1300,-180,790,2010,.28,.27],[14,-1300,-180,790,2060,.28,.28],
 [18,-1300,0,820,2180,.38,.26],[21,-1300,0,930,2290,.49,.29],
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
  const cut=el('cut').checked||(j?(u>=46&&u<87.85):(u>=14.95&&u<51.85))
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
 const flight=u<7?u+17:Math.max(u,24)
 aircraft(flight,a,b)
 if(u<8.15)parcel.visible=false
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
     u<7?'D1 · '+a.label:u<42?a.label:u<48?'D1 · Bay về trạm trung tâm':u<55?'D2 · Mang kiện tới tủ nhận':b.label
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
 jump(k==='grip'?32.3:k==='drone'?1.8:k==='world'?48:clock,k)
}
for(const btn of document.querySelectorAll('[data-t]'))btn.onclick=()=>jump(+btn.dataset.t,btn.dataset.k||'follow')
for(const id of ['source','target','guard','cut'])el(id).onchange=()=>{tracks();render(clock)}
el('home').onclick=()=>jump(0)
orbit.addEventListener('start',()=>{pause();manual=true})
orbit.addEventListener('change',()=>{if(manual)renderer.render(scene,cam)})
window.addEventListener('resize',resize)
window.seekDelivery=jump
window.inspectDelivery=()=>({clock,vehicle:skids.userData.vehicle,parcel:parcel.position.toArray(),drone:skids.position.toArray(),yaw:skids.rotation.z,
 jaws:clamps.map(c=>c.slide.position.x),trays:racks.flatMap(r=>r.children.filter(x=>x.userData.id==='L17').map(t=>t.position.toArray()))})
clock=0;resize()
