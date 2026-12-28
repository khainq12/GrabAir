import {track,coordinates} from './motion.js';
import {poseBlank,foldSeconds,foldSteps} from './folding.js';
import * as T from 'three';
import {OrbitControls} from 'three/addons/controls/OrbitControls.js';
import model from '../model.json';
const el=id=>document.getElementById(id);
const grossLimit=(model.maxParcelG/1000).toLocaleString('vi-VN')+' kg';
const renderer=new T.WebGLRenderer({alpha:true,antialias:true});
renderer.setPixelRatio(Math.min(devicePixelRatio,2));el('stage').appendChild(renderer.domElement);
const scene=new T.Scene(),cam=new T.OrthographicCamera(-1,1,1,-1,1,13000);
cam.up.set(0,0,1);
const orbit=new OrbitControls(cam,renderer.domElement);
scene.add(new T.HemisphereLight(0xfffdf8,0xe5e4e1,1.92));
for(const [x,y,z,c] of [[-1600,-2100,3500,2.1],[1000,1900,1900,1.2]]){const l=new T.DirectionalLight(0xffffff,c);l.position.set(x,y,z);scene.add(l)}
const grid=new T.GridHelper(2600,26,0x97948D,0xdedbd6);grid.rotation.x=Math.PI/2;grid.position.set(725,300,-3);scene.add(grid)
let objects=[],mode='cut',span=2100,shelf='Z',bolt;
const tone={F:'Khung',S:'Vỏ',P:'Mặt điều khiển',D:'Cửa',L:'Ngăn',E:'Khoang điện',Z:'Dẫn hướng Z',V:'Bàn nâng',B:'Càng tầng 1',C:'Càng tầng 2',K:'Hộp carton',R:'Bệ đáp',TL:'Cửa nóc',TR:'Cửa nóc',XL:'Căn ngang',XR:'Căn ngang',YF:'Căn dọc',YB:'Căn dọc'};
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
 scene.add(g);objects.push(g)
}
const opposite=new T.OrthographicCamera();
const paper=new T.Group(), panelsByName=new Map();
scene.add(paper);
function updatePaper(seconds){
 const state=poseBlank(model.blank,seconds);
 for(const o of panelsByName.values())o.visible=false;
 for(const part of state.parts){
   const {name,color,origin,u,v,n,holes,th}=part;
   let o=panelsByName.get(name);
   if(!o){
     const points=path=>path.map(([x,y])=>new T.Vector2(x,y));
     const outline=name==='tape'?[[0,0],[1,0],[1,42],[0,42]]:part.outline;
     const face=new T.Shape(points(outline));
     for(const hole of holes)face.holes.push(new T.Path(points(hole)));
     const geom=new T.ExtrudeGeometry(face,{bevelEnabled:false,depth:th});
     geom.translate(0,0,-th/2);
     o=new T.Group();mesh(o,geom,color);o.matrixAutoUpdate=false;
     panelsByName.set(name,o);paper.add(o);
   }
   o.visible=true;
   o.matrix.makeBasis(new T.Vector3(...u),new T.Vector3(...v),new T.Vector3(...n));
   if(name==='tape')o.matrix.scale(new T.Vector3(part.outline[1][0],1,1));
   o.matrix.setPosition(...origin);o.matrixWorldNeedsUpdate=true;
 }
 paper.position.set(0,0,0);paper.scale.setScalar(1);
 paper.rotation.set(-state.pitch,0,-state.az,'XYZ');
 // Compute the bounds only from parts present at this instant. Seeking
 // backwards past the tape must give the same framing as playing forwards.
 paper.updateMatrixWorld(true);
 const bounds=new T.Box3();
 for(const o of panelsByName.values())if(o.visible)bounds.expandByObject(o,true);
 const size=bounds.getSize(new T.Vector3()),center=bounds.getCenter(new T.Vector3());
 const frame=(width,height)=>Math.min((cam.right-cam.left)*.88/width,(cam.top-cam.bottom)*.78/height);
 const scale=T.MathUtils.lerp(frame(size.x,size.z),frame(415,565),state.focus);
 center.lerp(new T.Vector3(...state.target).applyEuler(paper.rotation),state.focus);
 paper.scale.setScalar(scale);paper.position.copy(center).multiplyScalar(-scale);
 el('params').textContent=state.label;
 el('foldStep').value=String(state.stage);
}
let panels=[];
function fit(){
 let w=el('stage').clientWidth,h=el('stage').clientHeight||600;renderer.setSize(w,h);
 panels=[[0,0,w,h]];
 if(mode==='box'){
   if(w>=h) {w=Math.floor(w/2);panels=[[0,0,w,h],[w,0,w,h]]}
   else {h=Math.floor(h/2);panels=[[0,h,w,h],[0,0,w,h]]}
 }
 let v=span/2*Math.max(1,h/w);Object.assign(cam,{left:-v*w/h,right:v*w/h,top:v,bottom:-v});cam.updateProjectionMatrix()
}
const groups={cut:'FLZVBCKR TL TR XL XR YF YB'.split(' '),full:[],lift:['Z','V','B','C','K'],top:['R','TL','TR','XL','XR','YF','YB'],box:['K'],drive:['E','P']};
let timeline=track(el('pose').value,el('flow').value),sec=0,running=false,lastFrame=0,frameId=0;
const skids=new T.Group();
for(const sign of [-1,1]){
 mesh(skids,new T.BoxGeometry(25,500,25),'252525',[sign*310,0,12.5]);
 for(const y of [-165,165])mesh(skids,new T.BoxGeometry(16,16,166),'4a4946',[sign*310,y,108]);
}
scene.add(skids);
const forkWindow=()=>el('flow').value==='receive'?[36,44]:[7,16];
const range=()=>mode==='fork'?forkWindow():[0,mode==='fold'?foldSeconds:timeline.duration];
function apply(){
 const v=timeline.sample(sec),slot=el('pose').value;
 const level=[0,1160,740,320][+slot[1]],center=slot[0]==='A'?275:1175;
 skids.visible=['cut','top','full'].includes(mode);
 skids.position.set(725+v.dx,300+v.dy,1530+v.alt);
 for(let o of objects){
  const m=o.userData,g=m.g;
  o.visible=mode==='full'||(mode==='cut'?!['D','S','P'].includes(g):!!groups[mode]?.includes(g));
  o.position.set(...coordinates(m,v,slot));
  if(m.id==='L07'||m.id==='X04')o.children[0].material.color.set(mode==='fork'?(m.id==='L07'?0x466d84:0xfa8932):'#'+m.c);
  if(mode==='fork'){
    const ledge=['L07','L08'].includes(m.id)&&Math.abs(m.p[0]-center)<181&&Math.abs(m.p[2]+30-level)<8;
    const pin=m.id==='L21' && m.p[2]===level && Math.abs(m.p[0]-center)<150;
    const bridge=m.id==='L18' && m.p[2]===level+6 && m.p[0]===center-155;
    o.visible=ledge||pin||bridge||g==='B'||g==='C'||g==='K'||m.slot===slot||m.owner===slot||
      (g==='V'&&['X01','X06','X07','X05','MX1','XP','MS'].includes(m.id));
    continue;
  }
  if(mode==='box'){
    if(g==='K')o.position.set(575,175,740);
    continue;
  }
  if(g==='T'){
    const active=!v.align && (m.slot===slot||m.owner===slot);
    if(mode==='lift')o.visible=active;
    continue;
  }
  if(g==='K')o.visible=o.visible&&!v.align;
 }
 grid.visible=['cut','full'].includes(mode);
 el('params').textContent=mode==='box'?'300 × 250 × 200 mm · 2 khe 46 × 14 mm · Bán kính góc 3 mm':mode==='drive'?'Tấm gá 360 × 1.050 mm':v.label;
 const [start,end]=range();
 paper.visible=mode==='fold';
 if(paper.visible)updatePaper(sec);
 if(mode==='fork'&&sec>=end)el('params').textContent=end===9?'Khay đã ra khỏi ngăn':'Khay tựa trên hai thanh';
 el('clock').textContent=Math.floor(sec-start)+' / '+(end-start)+' s';
 el('seek').value=Math.round((sec-start)/(end-start)*1000);
 if(bolt)bolt.update();draw()
}
function pause(){running=false;cancelAnimationFrame(frameId);el('play').textContent='Chạy'}
function tick(now){
 if(!running)return;
 const end=range()[1];
 sec=Math.min(end,sec+Math.min(150,now-lastFrame)/1000);
 lastFrame=now;apply();if(sec>=end)pause();else frameId=requestAnimationFrame(tick);
}
function restart(){
 pause();sec=0;timeline=track(el('pose').value,el('flow').value);
 if(mode==='fold')return view('fold');
 el('pose').disabled=el('flow').value==='center';
 view(el('flow').value==='center'?'top':mode==='fork'?'fork':'cut');
}
el('play').onclick=()=>{
 if(running)return pause();
 if(['box','drive'].includes(mode))view('cut');
 if(sec>=range()[1])sec=range()[0];
 running=true;lastFrame=performance.now();el('play').textContent='Dừng';frameId=requestAnimationFrame(tick)
};
el('seek').oninput=()=>{pause();const [start,end]=range();sec=start+Number(el('seek').value)/1000*(end-start);apply()};
for(const [at,label] of foldSteps)el('foldStep').add(new Option(label,String(at)));
el('foldStep').onchange=()=>{pause();sec=Number(el('foldStep').value);apply()};
el('flow').onchange=el('pose').onchange=el('reset').onclick=restart;
function view(k){
 if(k==='fold'||mode==='fold'){pause();if(k!==mode)sec=0}
 el('flow').disabled=k==='fold';
 el('foldStep').hidden=k!=='fold';
 el('params').hidden=k==='fold';
 el('flow').hidden=el('pose').hidden=k==='fold';
 el('pose').disabled=k==='fold'||el('flow').value==='center';
 if(k==='fork'&&el('flow').value==='center'){
   el('flow').value='dispatch';el('pose').disabled=false;
   timeline=track(el('pose').value,'dispatch');
 }
 if(k==='fork'&&mode!=='fork'){pause();sec=forkWindow()[0]}
 mode=k;if(bolt){scene.remove(bolt);bolt=null}if(['box','drive'].includes(mode))pause();
 if(k==='fork'&&(sec<range()[0]||sec>range()[1]))sec=range()[0];
 const slot=el('pose').value,left=slot[0]==='A',level=[0,1160,740,320][+slot[1]];
 let [c,p,s]=({fold:[[0,0,0],[0,-2800,0],740],fork:[[left?495:955,316,level-8],[left?2020:-2020,-2700,-1280],Math.max(730,1100*Math.min(1,el('stage').clientHeight/el('stage').clientWidth))],cut:[[725,310,995],[-2220,-3300,1090],2490],full:[[725,310,995],[1600,-3450,1170],2490],top:[[725,300,1510],[20,-890,3300],1790],lift:[[725,365,1000],[-1800,-3300,1300],2390],box:[[725,300,840],[-2750,-1350,1270],474],drive:[[725,580,735],[0,-3100,210],1630]})[k];
 cam.position.set(...p.map((v,i)=>v+c[i]));orbit.target.set(...c);span=s;cam.zoom=1;fit();orbit.update();
 el('info').textContent=mode==='box'?'Hai mặt hông đối diện · Tâm khe cách đáy 145 mm':'Tối đa '+grossLimit+' / kiện cả bao bì';
 if(k==='fork')el('info').textContent='X04 · 300 × 204 mm';
 if(k==='fold')el('info').textContent='Bìa 3 mm · Lưỡi 86 mm · Rãnh 96 mm · Chồng mí 36 mm';
 document.querySelectorAll('[data-v]').forEach(b=>b.classList.toggle('on',b.dataset.v===mode));apply()}
function draw(){
 if(!panels.length)return;
 if(mode==='box'){
   opposite.copy(cam);
   opposite.position.x=2*orbit.target.x-cam.position.x;
   opposite.lookAt(orbit.target);
 }
 renderer.setScissorTest(true);
 panels.forEach((r,i)=>{
   renderer.setScissor(...r);renderer.setViewport(...r);
   renderer.render(scene,i?opposite:cam);
 });
 renderer.setScissorTest(false);
}
for(let e of document.querySelectorAll('[data-v]'))e.onclick=()=>view(e.dataset.v)

orbit.addEventListener('change',draw);window.onresize=()=>{fit();apply()};
let down;
renderer.domElement.onpointerdown=e=>down=[e.clientX,e.clientY];
renderer.domElement.onpointerup=e=>{if(!down||Math.hypot(e.clientX-down[0],e.clientY-down[1])>6)return;let r=renderer.domElement.getBoundingClientRect();const ray=new T.Raycaster();ray.setFromCamera(new T.Vector2(2*(e.clientX-r.left)/r.width-1,1-2*(e.clientY-r.top)/r.height),cam);
 if(mode==='box')return;
 let o=ray.intersectObjects(objects.filter(x=>x.visible),true).find(i=>i.object.isMesh)?.object;if(!o)return;
 while(!o.userData.id)o=o.parent;let m=o.userData;el('info').textContent=m.id+'   ·   '+(model.parts[m.id]?.title||tone[m.g])+'   ·   '+m.d.join(' × ')+' mm';if(bolt)scene.remove(bolt);bolt=new T.BoxHelper(o,0xe65c30);scene.add(bolt);draw()};
el('fit').onclick=()=>view(mode);
view(location.hash==='#fold'?'fold':'cut');
