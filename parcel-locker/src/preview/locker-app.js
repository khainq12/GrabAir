// Adapted from phan_mem/mau/ung_dung_doi_tac.html, partner-side example, offline only.
import matrix from './pickup-qr.json'
import sendQR from './send-qr.json'
import jsQR from 'jsqr'
const byId=id=>document.getElementById(id)
const sampleQR=byId('demoqr'),brush=sampleQR.getContext('2d')
let current=-1
const events=[
 ['Đã nhận đơn','D1 đang đến tủ gửi',1],
 ['Đã gửi kiện','D1 đang chờ nhận kiện trên nóc tủ',1],
 ['D2 đang giao hàng','Tủ Bệnh viện Hà Đông',1],
 ['Hàng đã tới, ô số 4','Tủ Bệnh viện Hà Đông · Ngăn B2',2],
 ['Đã xác thực QR','Mời bạn lấy hàng ở ngăn B2',2],
 ['Bạn đã nhận hàng','Tủ Bệnh viện Hà Đông',3],
 ['D1 đã đáp tại tủ gửi','Chờ shipper đóng gói',1],
 ['D1 mang kiện về trạm','Đã nhận kiện từ shipper',2]
]
function syncPhone(sending,t){
 const id=sending?(t<-13.25?0:t<-12.35?1:t<-4?2:t<3.65?11:t<8.8?8:t<11.15?9:t<24.47?10:t<52?3:12):(t<44?4:t<51.08?5:t<58.97?6:7)
 if(id===current)return
 current=id
 const shop=id>=8&&id<=10,qr=id===5||id===8||id===9
 byId('mobile').querySelector('.dau h1').textContent=shop?'Ứng dụng shipper':'Ứng dụng mẫu'
 byId('mobile').querySelector('.dau p').textContent=shop?'Đơn gửi của khách':'Khách thử C'
 byId('dat_hang').hidden=id>1
 byId('theo_doi').hidden=id<2
 byId('dat').classList.toggle('pressed',id===1)
 if(id<2)return
 const [headline,description,i]=shop?[
 ['Mã gửi hàng','Đưa mã này vào đầu đọc trên tủ',0],
 ['Đang quét mã gửi','Giữ yên điện thoại trước đầu đọc',0],
 ['Đã xác thực mã gửi','Mời đặt kiện vào ngăn B2',1]
 ][id-8]:events[id>=11?id-5:id-2]
 byId('lon').textContent=headline
 byId('phu').textContent=description
 byId('khung_qr').hidden=!qr
 if(qr){
  const q=shop?sendQR:matrix
  sampleQR.width=sampleQR.height=q.length*10
  brush.fillStyle='white';brush.fillRect(0,0,sampleQR.width,sampleQR.height)
  brush.fillStyle='#161428';q.forEach((row,i)=>row.forEach((v,j)=>{if(v)brush.fillRect(j*10,i*10,10,10)}))
  byId('khung_qr').querySelector('p').innerHTML=shop?'Mã gửi dùng một lần.':'Đưa mã này vào máy quét ở tủ.<br>Mã dùng một lần.'
 }
 byId('moi').hidden=id!==7
 byId('done').hidden=id!==6&&id!==7&&id!==10
 byId('air').hidden=id!==4&&id!==12
 byId('waiting').hidden=id!==2&&id!==3&&id!==11
 byId('waiting').textContent=id===2?'Đang điều drone':id===11?'Drone chờ tại tủ':'Kiện đã sẵn sàng'
 const steps=shop?['Quét mã gửi','Đặt kiện vào tủ','Đóng cửa ngăn']:sending?['GrabAir nhận đơn','D1 chờ tại tủ gửi','D1 mang kiện về trạm']:['GrabAir nhận đơn','Drone bay tới tủ','Bạn quét QR lấy hàng']
 const stage=id===2?0:id===3?2:i
 byId('moc').querySelectorAll('li').forEach((li,n)=>{li.textContent=steps[n];li.className=n<stage?'roi':n===stage?'dang':''})
}


import * as T from 'three'
import model from '../model.json'
import { mountPickup } from './visitor.js'
import { departure } from './courier.js'
import { packStart, packEnd, extra, packSteps } from './packing.js'
import { coordinates } from './motion.js'
import { el, renderer, scene, cam, orbit, ease, mix, animation, racks, bases, shade, skids, parcel, aircraft, setDoors, shadow, V } from './station.js'

const client=mountPickup({T,scene,shadow,parcel,ease,V})
const shelf=animation('B2','dispatch'),store=animation('B2','receive')
const rack=racks[1]
racks[0].visible=bases[0].visible=false
const camera2=cam.clone()
orbit.enabled=false
renderer.setClearColor(0xf7f7f3,1)
renderer.autoClear=false
const host=el('stage')
let W,H,send=true,seconds=0,playing=false,request,stamp=0
// Simulated stable net reading. The carrier and fixture are tared, packaging stays on the scale.
const shippingLimit=model.maxParcelG
const intakeGrams=g=>Math.floor((g+5)/10)*10
const toKg=g=> (intakeGrams(g)/1000).toLocaleString('vi-VN',{minimumFractionDigits:2,maximumFractionDigits:2})+' kg'
function verdict(netG,stable){
 if(!Number.isFinite(netG)||netG<=0||!stable)return 'hold'
 return intakeGrams(netG)>shippingLimit?'overweight':'accept'
}
const demoG=3200
let overload=false
const refuse=()=>overload&&verdict(demoG,true)==='overweight'
const weighingPhases=[[0,'Mang kiện đến tủ'],[3.65,'Mở mã gửi'],[5.5,'Giơ điện thoại'],[7.1,'Đưa mã vào đầu đọc'],[8.8,'Quét mã gửi'],[11.15,'Đã xác thực mã gửi'],[13.2,'Mở ngăn B2'],[16.65,'Đặt kiện'],[23.14,'Đóng cửa'],[24.6,'Khóa ngăn B2'],[25,'Đưa càng vào B2'],[29,'Nhấc khay'],[30,'Cân kiện'],[32.5,'Từ chối nhận kiện'],[33.5,'Hạ khay'],[35.5,'Thu càng'],[39,'Mở lại ngăn B2'],[42,'Lấy lại kiện'],[47.65,'Đóng cửa'],[49.2,'Shipper mang kiện về xe'],[53.35,'Đặt lại kiện lên giá sau'],[55,'Trở lại yên xe'],[56.53,'Lên xe'],[58.98,'Shipper chở kiện về'],[63.28,'Đã trả lại kiện']]
let massStage=''
const report=(at)=>{
 const status=at<24.5?'':at<29?'lock':at<30?'lift':at<32.5?'weigh':at<33.5?'reject':at<35.5?'lower':at<39?'retract':at<47.65?'return':at<49.2?'close':'returned'
 const payload={
  lock:['Kiểm tra kiện','Ngăn B2 đã khóa','Đang đưa càng vào ngăn','Vui lòng chờ kết quả cân.'],
  lift:['Kiểm tra kiện','Ngăn B2 đã khóa','Đang nhấc khay','Vui lòng chờ kết quả cân.'],
  weigh:['Đang cân kiện','Ngăn B2 đã khóa','Đang chờ số cân ổn định','Vui lòng chờ tại tủ.'],
  reject:['Từ chối nhận kiện','Ngăn B2 đã khóa','Kiện vượt mức cho phép','Chờ tủ hạ khay.'],
  lower:['Từ chối nhận kiện','Ngăn B2 đã khóa','Đang hạ khay','Vui lòng chờ cửa mở.'],
  retract:['Từ chối nhận kiện','Ngăn B2 đã khóa','Đang thu càng nâng','Vui lòng chờ cửa mở.'],
  return:['Từ chối nhận kiện','Ngăn B2 đang mở','Lấy lại kiện ở ngăn B2','Chia nhỏ đơn hoặc giảm khối lượng trước khi gửi lại.'],
  close:['Đang đóng cửa','Đã lấy kiện ra khỏi B2','Kiện vượt mức cho phép','Đơn chưa được gửi.'],
  returned:['Đã trả lại kiện','Ngăn B2 đã đóng','Đơn chưa được gửi','Mỗi kiện tối đa '+toKg(shippingLimit)+' cả hộp.']
 }
 return {status,info:payload[status]}
}
function loadPhone(at){
 const {status,info}=report(at)
 if(status===massStage)return
 massStage=status
 current=-1
 const passed=at>=32.5, panel=byId('weighPanel')
 panel.hidden=false
 panel.classList.toggle('over',passed)
 for(const e of ['dat_hang','waiting','air','khung_qr','done','moc','moi'])byId(e).hidden=true
 byId('theo_doi').hidden=false
 byId('mobile').querySelector('.dau h1').textContent='Ứng dụng shipper'
 byId('mobile').querySelector('.dau p').textContent='Đơn gửi của khách'
 byId('lon').textContent=info[0]
 byId('phu').textContent=passed?'Vượt '+toKg(demoG-shippingLimit)+' so với giới hạn':info[1]
 byId('weighReading').textContent=passed?toKg(demoG):'— kg'
 byId('loadCap').textContent=toKg(shippingLimit)
 const percent=g=>Math.min(100,g/4000*100)+'%'
 byId('inRange').style.width=percent(passed?shippingLimit:0)
 byId('excess').style.width=percent(passed?demoG-shippingLimit:0)
 panel.querySelector('i').style.left=percent(shippingLimit)
 byId('weighAction').textContent=info[2]
 byId('weighNext').textContent=info[3]
}
function weighPath(at){
 // Same fork path as dispatch up to 8 mm clear of the fixed ledges, then reverse it.
 const leg=at<=30?Math.max(0,at-24):at<=33.5?6:Math.max(0,6-(at-33.5))
 const v=shelf.sample(leg+15)
 v.angle=(ease((at-39)/1.35)-ease((at-47.65)/1.45))*Math.PI*.51
 return v
}
let lastPose
window.inspectLoad=()=>({...lastPose})
window.sampleNetMass=verdict


// Eight seconds between docking and the walk to B2, shared by both send paths.
const lead=24
const normalTrip=departure(false),returnTrip=departure(true)
const stop=()=>send?lead+extra+(refuse()?returnTrip.finish+1:67):68
const arrival=[[-24,'Đặt hàng'],[-21.3,'Khách đưa hàng'],[-19.55,'Shipper nhận hàng'],[-16,'Đặt hàng lên giá sau'],[-13,'Lên xe'],[-10.3,'Đi đến tủ gửi'],[-8,'Shipper đến tủ gửi'],[-5.46,'Dựng xe'],[-3.34,'Lấy kiện trên giá sau']]
const phases=()=>refuse()?weighingPhases:send?[[0,'Mang kiện đến tủ'],[3.65,'Mở mã gửi'],[5.5,'Giơ điện thoại'],[7.1,'Đưa mã vào đầu đọc'],[8.8,'Quét mã gửi'],[11.15,'Đã xác thực mã gửi'],[13.2,'Mở ngăn B2'],[16.65,'Đặt kiện'],[23.14,'Đóng cửa'],[25,'Lấy khay'],[30,'Cân kiện'],[33,'Shipper quay lại xe'],[37.05,'Lên xe'],[39.5,'Shipper đi về'],[43.8,'Kẹp kiện'],[45,'Hạ khay'],[52,'Thu thanh đẩy'],[54,'D1 bay về trạm trung tâm'],[56,'Trả khay'],[64,'Hoàn tất']]:[[0,'D2 đến tủ nhận'],[5,'Lấy khay'],[10,'Drone hạ cánh'],[13,'Căn tâm'],[17,'Nâng khay'],[23,'Nhả kiện'],[25,'Hạ khay'],[34,'Drone rời trạm'],[36,'Lưu kiện'],[44,'Đến tủ nhận'],[48,'Quét QR'],[51.1,'Xác thực B2'],[52.6,'Mở cửa'],[55.4,'Lấy kiện'],[60.8,'Đóng cửa'],[62.4,'Rời tủ']]
function timeline(clock,real=clock){
 const at=send&&clock<0?Math.min(0,clock+lead-16):clock
 const s=send?Math.min(at,4.2)+Math.max(at-15.2,0):at
 const q=send?at-25:s
 const air=at<0?Math.max(12,24+at):refuse()?24:Math.max(24,at-12)
 const dispatch=at<0?Math.max(0,at+7):at<25?15:at<30?at-9:at<33?21:at-12
 const returning=refuse()&&at>=24.5
 const v=returning?weighPath(at):send?shelf.sample(dispatch):store.sample(q)
 if(send&&q<=0&&!returning){v.angle=(ease((at-13.2)/1.66)-ease((s-12.14)/1.34))*Math.PI*.51;v.by=0;v.bz=744}
 if(!send&&q>=44){v.angle=(ease((s-52.55)/1.3)-ease((s-60.8)/1.45))*Math.PI*.51;v.by=0;v.bz=744}
 for(const o of rack.children){
   const m=o.userData
   if(m.g==='guard')continue
   o.position.set(...coordinates(m,v,'B2'))
   setDoors(o,m,v.angle,1175,740)
 }
 const t=send?air:q<9?48+q*5/9:44+q
 aircraft(t,v,v,false)
 if(send&&t<48){skids.position.x+=2600;parcel.position.x+=2600}
 if(send&&t>=48){skids.visible=false;parcel.visible=false}
 if(send&&at<0)parcel.visible=false
 if(send&&at<=-12)skids.visible=false
 shade.visible=skids.visible&&Math.abs(skids.position.x-1300)<535;shade.position.x=skids.position.x;shade.position.y=skids.position.y;shade.material.opacity=Math.max(.08,1-(skids.position.z-1530)/490)
 if(!send&&s>=44||send&&at>=0&&s<=17){
  parcel.visible=true;parcel.position.set(1750,0,744);parcel.rotation.z=0
 }
 if(returning){
   parcel.visible=clock<=returnTrip.finish;parcel.rotation.z=0;parcel.position.set(1750,0,v.pz+4)
 }
 client.actor(send?(at<0?-2:s):s-44,send,clock,refuse(),real)
 if(returning)loadPhone(at)
 else{
   byId('weighPanel').hidden=true;massStage=''
   syncPhone(send,at)
 }
 lastPose={packing:client.packingState(),parcelVisible:parcel.visible,at:clock,vehicle:skids.userData.vehicle,alt:skids.position.z,center:[v.cx,v.cy],angle:v.angle,door:v.door,px:v.px,pz:v.pz,x:v.x,z:v.z,parcel:parcel.position.toArray(),drone:skids.visible,scale:massStage}

}
function setPOV(camera,x,y,z,angle,tilt,h,aspect){
 const c=V(x,y,z);camera.up.set(0,0,1)
 camera.position.set(x+4800*Math.sin(angle),y-4800*Math.cos(angle),z+4800*Math.tan(tilt))
 camera.lookAt(c);Object.assign(camera,{left:-h*aspect/2,right:h*aspect/2,top:h/2,bottom:-h/2})
 camera.updateProjectionMatrix()
}
function layout(){
 W=host.clientWidth;H=host.clientHeight
 const mob=document.getElementById('right');el('mobile').style.transform='scale('+Math.min(mob.clientWidth*.915/356,mob.clientHeight*.92/682)+')'
 renderer.setSize(W,H)
 const aspect=Math.floor(W/2)/H
 setPOV(cam,1440,-274,1125,-.85,.265,Math.max(2860,2420/aspect),aspect)
 setPOV(camera2,1300,10,1180,.39,.208,Math.max(2770,2020/aspect),aspect)
}
const sensor=new T.PerspectiveCamera(46,1.6,3,2100)
sensor.up.set(0,0,1);sensor.position.set(1259,-337,968.5);sensor.lookAt(1259,-480,968.5)
const sensorImage=new T.WebGLRenderTarget(384,240)
sensorImage.texture.colorSpace=T.SRGBColorSpace
const pixels=new Uint8Array(384*240*4),upside=new Uint8ClampedArray(pixels.length)
let accepted=false,detected=''
const pip=new T.Scene(),flat=new T.OrthographicCamera(-1,1,1,-1,.01,10)
flat.position.z=1
const overlay=new T.Mesh(new T.PlaneGeometry(2,2),new T.ShaderMaterial({
 uniforms:{source:{value:sensorImage.texture},status:{value:0},sweep:{value:.5}},
 vertexShader:'varying vec2 pos;void main(){pos=uv;gl_Position=vec4(position.xy,0.,1.);}',
 fragmentShader:`uniform sampler2D source; uniform float status; uniform float sweep; varying vec2 pos;
 void main(){
 vec2 xy=abs(pos-0.5)*vec2(1.6,1.);
 vec2 dist=max(xy-vec2(.738,.438),0.);
 float border=length(dist);
 if(border>.062)discard;
 vec3 rgb=texture2D(source,pos).rgb;
 vec3 accent=status>1.5?vec3(.01,.82,.42):status>.5?vec3(1.,.048,.014):vec3(.9,.93,.96);
 if(border>.048)rgb=vec3(.065,.092,.102);
 if(status>=0.)if((xy.x>.32&&xy.x<.345&&xy.y<.345&&xy.y>.235)||(xy.y>.32&&xy.y<.345&&xy.x<.345&&xy.x>.235))rgb=accent;
 if(status>.5&&status<1.5&&xy.x<.343){float delta=abs(pos.y-sweep);rgb=mix(rgb,accent,.95*(1.-smoothstep(.005,.018,delta))+.035*exp(-delta*24.));}
 if(status>1.5&&border>.041)rgb=accent;
 gl_FragColor=vec4(rgb,1.);
 #include <colorspace_fragment>
 }`,depthWrite:false,depthTest:false}))
pip.add(overlay)
function readCode(test){
 client.display(true)
 for(const o of rack.children)o.visible=true
 const beam=scene.getObjectByName('scanGuide')
 const on=beam.visible;beam.visible=false
 renderer.setScissorTest(false);renderer.setRenderTarget(sensorImage);renderer.clear()
 renderer.render(scene,sensor)
 if(test){
  renderer.readRenderTargetPixels(sensorImage,0,0,384,240,pixels)
  for(let i=0;i<240;i++)upside.set(pixels.subarray(i*1536,(i+1)*1536),(239-i)*1536)
  const result=jsQR(upside,384,240,{inversionAttempts:'dontInvert'})
  detected=result?.data||''
  accepted=detected==='GA-SEND-DEMO-04'
 }
 renderer.setRenderTarget(null)
 renderer.setClearColor(0xf7f7f3,1)
 beam.visible=on
}
function readerImage(t){
 overlay.material.uniforms.status.value=t>=11.15?2:t>=8.8?1:0
 overlay.material.uniforms.sweep.value=.17+.66*ease((t-8.8)/2.35)
 const height=Math.floor(Math.min(.224*H,.148*W)),width=Math.round(height*1.6)
 renderer.setViewport(Math.round(W/4-width/2),H-height-Math.ceil(H*.018),width,height)
 renderer.render(pip,flat)
}
window.checkReader=()=>({accepted,detected,seconds})
byId('skipScan').onclick=()=>{select(true,lead+extra+3.5,overload);el('speed').value='1.5';play()}


const detailCam=new T.OrthographicCamera(-219,219,137,-137,2,2000)
detailCam.up.set(0,0,1);detailCam.position.set(1750,-1080,728);detailCam.lookAt(1750,0,728)
const weightMesh=rack.children.find(o=>o.userData.id==='E33').children[0]
const tint=weightMesh.material.color.clone()
function scaleImage(t){
 const shown=[]
 for(const obj of rack.children){
  if(!obj.visible)continue
  if(['B','V','C','T'].includes(obj.userData.g)||obj.userData.owner==='B2'||(obj.userData.id==='L07'&&obj.userData.p[1]>300))continue
  shown.push(obj);obj.visible=false
 }
 weightMesh.material.color.setHex(t>=32.5?0xf4491e:0xf5a123)
 renderer.setScissorTest(false)
 renderer.setRenderTarget(sensorImage)
 renderer.setClearColor(0xe2e4e1,1);renderer.clear()
 renderer.render(scene,detailCam)
 renderer.setRenderTarget(null);renderer.setClearColor(0xf7f7f3,1)
 for(const obj of shown)obj.visible=true
 weightMesh.material.color.copy(tint)
 overlay.material.uniforms.status.value=-1
 const height=Math.floor(Math.min(.23*H,.155*W)),width=Math.round(height*1.6)
 renderer.setViewport(Math.round(3*W/4-width/2),H-height-Math.ceil(H*.018),width,height)
 renderer.render(pip,flat)
}

// Only the sender's camera follows pickup and packing.
function approachView(local,clock){
 const aspect=Math.floor(W/2)/H
 if(send&&clock< -8){
   setPOV(cam,2600,-2110,914,-.85,.22,Math.max(2220,2890/aspect),aspect)
   return
 }
 const time=clock-packStart
 const work=send?ease((time+.3)/3.9)-ease((time-18.7)/3.45):0
 const {leave,finish}=refuse()?returnTrip:normalTrip
 const departureView=ease((local-leave+.44)/2.37)-(refuse()?0:ease((local-finish)/1.44))
 const f=send?ease((local+10)/2.1)-ease((local-.58)/3.62)+departureView:0
 const normal=Math.max(2860*aspect,2420)
 const full=normal+Math.max(0,4540-normal)*f
 const width=full*(1-work)+Math.max(1920*aspect,1550)*work
 const shift=Math.min(1070,Math.max(0,3340-full/2))*f*(1-work)
 setPOV(cam,1440-1070*work,-274-380*work,1125-135*work,-.85-.21*work,.265+.33*work,width/aspect,aspect)
 cam.left=shift-width/2;cam.right=shift+width/2
 cam.top=width/aspect/2;cam.bottom=-cam.top
 cam.updateProjectionMatrix()
}
function show(s){
 seconds=Math.max(0,Math.min(stop(),s))
 const clock=send?seconds-lead:seconds,site=send&&clock< -8
 const packing=send&&clock>=packStart&&clock<packEnd
 let local=send&&clock>=packStart?clock-extra*Math.min(1,(clock-packStart)/(packEnd-packStart)):clock
 if(send&&local<8.8){accepted=false;detected=''}
 if(send&&local>=11.15&&!accepted){
   timeline(10);readCode(true)
   if(!accepted){local=10;seconds=lead+extra+local}
 }
 approachView(local,clock)
 timeline(local,clock)
 if(send&&local>=7.86&&local<12.54)readCode(local>=8.8&&local<11.15&&!accepted)
 renderer.setScissorTest(false);renderer.clear()
 renderer.setScissorTest(true)
 const visible=parcel.visible
 const station=[rack,bases[1],skids,shade],shown=station.map(o=>o.visible)
 for(let i=0;i<2;i++){
  if(site)station.forEach((o,j)=>o.visible=i===1&&shown[j])
  client.display(i===0)
  for(const o of rack.children){
    const m=o.userData
    o.visible=!i||!['P','S','D'].includes(m.g)
  }
  if(i&&parcel.position.y< -460&&parcel.position.z<1200)parcel.visible=false
  const box=[i*(Math.floor(W/2)+1),0,Math.floor(W/2)-1,H]
  renderer.setScissor(...box);renderer.setViewport(...box)
  renderer.render(scene,i?camera2:cam)
 }
 parcel.visible=visible;renderer.setScissorTest(false)
 if(send&&local>=7.86&&local<12.54)readerImage(local)
 if(refuse()&&local>=25.1&&local<38.5)scaleImage(local)
 el('status').textContent=packing?packSteps.filter(([t])=>t<=clock-packStart).at(-1)[1]:(local<0?arrival:phases()).filter(([t])=>t<=local).at(-1)[1]
 el('seek').value=seconds*100
}
function pause(){playing=false;cancelAnimationFrame(request);el('play').textContent='Chạy'}
function refresh(now){
 if(!playing)return
 show(seconds+Math.max(0,Math.min(.4,(now-stamp)/1000))*Number(el('speed').value));stamp=now
 if(seconds>=stop())pause();else request=requestAnimationFrame(refresh)
}
function play(){
 if(playing)return pause()
 if(seconds>=stop())show(0)
 stamp=performance.now();playing=true;el('play').textContent='Dừng';request=requestAnimationFrame(refresh)
}
function select(out,t=0,exception=false){
 overload=exception&&out
 el('over').classList.toggle('active',overload)
 el('jumpLoad').hidden=!overload
 pause();if(out!==send){accepted=false;detected=""};send=out;el('seek').max=stop()*100
 el('send').classList.toggle('active',send&&!overload);el('receive').classList.toggle('active',!send)
 show(t)
}
el('send').onclick=()=>{select(true);play()}
el('receive').onclick=()=>{select(false);play()}
el('play').onclick=play;el('start').onclick=()=>select(send,0,overload)
el('over').onclick=()=>{select(true,0,true);play()}
el('jumpLoad').onclick=()=>{select(true,lead+extra+22.5,true);play()}
window.inspectOver=(t)=>{select(true,t,true);return [cam,camera2].map(k=>k.matrixWorld.elements.slice())}
el('seek').oninput=e=>{pause();show(+e.target.value/100)}
window.addEventListener('resize',()=>{layout();show(seconds)})
window.inspectPair=(a,s)=>{select(a,s);return [cam,camera2].map(k=>k.matrixWorld.elements.slice())}
layout();select(true);play()
