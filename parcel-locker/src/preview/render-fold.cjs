const fs=require('fs'),{createCanvas}=require('@napi-rs/canvas'),{ShapeUtils,Vector2}=require('three'),sharp=require('sharp')
// Build the animation from the same poses as Parcel-Locker.html.
;(async()=>{
const {poseBlank,foldSeconds}=await import('data:text/javascript;base64,'+fs.readFileSync('folding.js').toString('base64'))
const data=require('../model.json').blank;
const {cos,sin,min,max,hypot}=Math,S=1.5,w=1080*S,h=680*S
function project(t){
 const f=poseBlank(data,t),{az,pitch,detail}=f;
 const proj=([x,y,z])=>[x*cos(az)+y*sin(az),-z*cos(pitch)+(y*cos(az)-x*sin(az))*sin(pitch),-z*sin(pitch)-(y*cos(az)-x*sin(az))*cos(pitch)]
 const points=f.parts.flatMap(m=>m.outline.map(p=>proj(m.xyz(p))))
 const [[l,r],[u,b]]=[0,1].map(i=>[min(...points.map(q=>q[i])),max(...points.map(q=>q[i]))]);
 const width=998-373*detail,scale=(1-f.focus)*min(width/(r-l),506/(b-u))+f.focus*min(width/415,510/565)
 const [tx,ty]=proj(f.target),cx=(l+r)/2*(1-f.focus)+tx*f.focus,cy=(u+b)/2*(1-f.focus)+ty*f.focus
 function point(p){const [x,y,z]=proj(p);return [S*(540-194*detail+scale*(x-cx)),S*(373+scale*(y-cy)),z*scale*S]}
 const faces=[],edges=[]
 for(const v of f.parts)for(const p of v.outline){
   const [x,y]=point(v.xyz(p,0));
   if(y/S<98||y/S>663||x<0||x>w)throw Error('Clipped pose '+t+' '+[x/S,y/S])
 }
 for(const m of f.parts){
   const rgb=m.color.match(/../g).map(v=>parseInt(v,16));
   let n=proj(m.n);if(n[2]<0)n=n.map(v=>-v)
   const light=.72+.4*max(0,(-n[0]*.44-n[1]*.57+n[2]*.68));
   const shade=rgb.map(v=>Math.round(v*light))
   const side=rgb.map(v=>Math.round(v*.55))
   const arr=[m.outline,...m.holes];
   const rings=[-1,1].map(s=>arr.map(r=>r.map(p=>point(m.xyz(p,m.th*s/2)))))
   if(!m.name.startsWith('hinge'))edges.push(...rings[0],...rings[1])
   for(const poly of rings){
    const vs=poly.flat(),xy=poly.map(r=>r.map(v=>new Vector2(v[0],v[1])))
    for(const ids of ShapeUtils.triangulateShape(xy[0],xy.slice(1)))faces.push([...ids.map(i=>vs[i]),shade])
   }
   rings[0].forEach((r,k)=>r.forEach((a,i)=>{
     const j=(i+1)%r.length,b=r[j],c=rings[1][k][j],d=rings[1][k][i]
     faces.push([a,b,c,side],[a,c,d,side])
   }))
 }
 return {...f,faces,edges}
}
function draw(t){
 const f=project(t),c=createCanvas(w,h),ctx=c.getContext('2d')
 ctx.fillStyle='#f9f8f4';ctx.fillRect(0,0,w,h)
 const im=ctx.getImageData(0,0,w,h),px=im.data,zz=new Float32Array(w*h).fill(-1e6);
 for(const [A,B,C,col] of f.faces){
  const [x,y,z]=A,dx=B[0]-x,dy=B[1]-y,ex=C[0]-x,ey=C[1]-y,det=dx*ey-dy*ex;
  if(Math.abs(det)<.0001)continue
  const xa=Math.ceil(min(x,B[0],C[0])),xb=max(x,B[0],C[0]),ya=Math.ceil(min(y,B[1],C[1])),yb=max(y,B[1],C[1])
  for(let j=ya;j<=yb;j++)for(let i=xa;i<=xb;i++){
   const u=((i-x)*ey-(j-y)*ex)/det,v=((j-y)*dx-(i-x)*dy)/det;if(u<-.000001||v<-.000001||u+v>1.000001)continue
   const k=j*w+i,d=z+u*(B[2]-z)+v*(C[2]-z);if(d<zz[k])continue;zz[k]=d;
   px[k*4]=col[0];px[k*4+1]=col[1];px[k*4+2]=col[2];
  }
 }
 const samples=[1,-1,w,-w,4,-4,4*w,-4*w,12,-12,12*w,-12*w,29,-29,29*w,-29*w]
 for(let i=0;i<zz.length;i++){
  const z=zz[i];if(z< -1e5)continue
  let ao=1
  for(let d=0;d<16;d++){const r=d<4?1:d<8?4:d<12?12:29,a=zz[i+samples[d]]-z;
   if(d<4&&a< -7)ao-=.148
   if(a>1.4*r&&a<180)ao-=.047
  }
  for(let ch=0;ch<3;ch++)px[i*4+ch]*=max(.4,ao);
 }
 for(const loop of f.edges)loop.forEach((a,j)=>{
   const b=loop[(j+1)%loop.length],m=Math.ceil(hypot(a[0]-b[0],a[1]-b[1]));
   for(let i=0;i<m;i++){
     const x=a[0]+(b[0]-a[0])*i/m,y=a[1]+(b[1]-a[1])*i/m,z=a[2]+(b[2]-a[2])*i/m;
     for(let u=Math.floor(x);u<=Math.ceil(x);u++)for(let v=Math.floor(y);v<=Math.ceil(y);v++){
       const k=v*w+u;if(zz[k]-z>1.25||zz[k]< -10000)continue;
       const alpha=.68*max(0,1.2-hypot(u-x,v-y));
       for(let q=0;q<3;q++)px[k*4+q]=px[k*4+q]*(1-alpha)+[98,57,21][q]*alpha
     }
   }
 })
 ctx.putImageData(im,0,0);ctx.scale(S,S)
 function label(x,y,s,sz=23,col='#322b23',align='left'){ctx.fillStyle=col;ctx.font='bold '+sz+'px Arial';ctx.textAlign=align;ctx.textBaseline='middle';ctx.fillText(s,x,y)}
 label(36,49,f.label,32)
 label(1044,48,'BOX',27,'#835733','right')
 ctx.fillStyle='#ded8ce';ctx.fillRect(36,86,1008,3);ctx.fillStyle='#ae7436';ctx.fillRect(36,86,1008*t/foldSeconds,3)

 if(f.detail>0){
   ctx.globalAlpha=f.detail
   const z=f.zoom;const scale=1.29+2.78*z,cx=835,cy=307+119*z;
   const x=q=>cx+(q-123.5)*scale,y=q=>cy-q*scale;
   ctx.save()
   ctx.beginPath();ctx.rect(666,156,376,440);ctx.clip()
   function path(a,color){
    ctx.strokeStyle=color;ctx.lineCap='round';ctx.lineJoin='round';ctx.lineWidth=scale*data.t;ctx.beginPath()
    a.forEach(([u,v],i)=>i?ctx.lineTo(x(u),y(v)):ctx.moveTo(x(u),y(v)))
    ctx.stroke()
   }
   path([[0,80],...f.section.slice(0,2)],'#7e532b')
   path([[data.b,80],...f.front],'#855a2d')
   path(f.section.slice(1),'#ca5d12')
   ctx.restore()
   label(cx,155,'Mặt cắt giữa đáy',23,'#443527','center')
   if(t>=15.3&&t<19.65)label(cx,597,'Lưỡi 86 mm  /  Rãnh 96 mm',21,'#874615','center')
   if(t>=19.65&&t<24.4)label(cx,597,'Hai nếp cách nhau 10 mm',21,'#473320','center')
   if(t>=26.15){
    const a=x(f.front[1][0]),b=x(f.section[3][0])
    ctx.beginPath();ctx.lineWidth=1.7;ctx.strokeStyle='#764319';
    for(const v of [a,b]){ctx.moveTo(v,387);ctx.lineTo(v,354)}
    ctx.moveTo(a,362);ctx.lineTo(b,362);ctx.stroke()
    label((a+b)/2,334,'36 mm',21,'#774315','center')
   }
   ctx.globalAlpha=1
 }
 const out=createCanvas(1080,680),o=out.getContext('2d');o.imageSmoothingQuality='high';o.drawImage(c,0,0,1080,680);return out
}
const frames=[],delays=[],fps=10
 for(let i=0;i<=foldSeconds*fps;i++){
   const c=draw(i/fps)
   const data=c.getContext('2d').getImageData(0,0,1080,680).data
   const p=Buffer.allocUnsafe(1080*680*3)
   for(let j=0,k=0;j<data.length;j+=4){p[k++]=data[j];p[k++]=data[j+1];p[k++]=data[j+2]}
   frames.push(p)
   delays.push([0,73,117,134,151,169,196,215,242,264,301,335,360].includes(i)?(i===264||i===360?1200:380):100)
 }
 await sharp(Buffer.concat(frames),{raw:{width:1080,height:680*frames.length,pageHeight:680,channels:3},limitInputPixels:false})
   .gif({delay:delays,dither:0,effort:2,loop:0,colours:128}).toFile('../../BOX/IMG/Fold.gif')
})().catch(e=>{console.error(e);process.exitCode=1})
