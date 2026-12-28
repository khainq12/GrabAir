// Positions in mm. One L17 carrier per slot, resting on both fixed L07 rails.
// X04 contacts its underside. Only the carton can leave on the aircraft.
export function track(slot, mode) {
 const level=[1160,740,320][Number(slot[1])-1], side=slot[0]==='A'?-450:450;
 const take=mode==='dispatch', align=mode==='center', top=1547;
 const low=level-8, high=level+8;
 let t=0, pose={z:align?740:low,x:0,px:side,pz:level,door:0,cx:0,cy:0,alt:260,dx:62,dy:-48};
 const frames=[];
 function move(seconds,label,changes={}) {
   frames.push({t,label,...pose}); pose={...pose,...changes}; t+=seconds;
 }
 function collect(){
   move(1,slot);
   move(3,'Đưa càng vào '+slot,{x:side});
   move(1,'Chạm đáy khay',{z:level});
   move(1,'Nhấc khay khỏi gờ',{z:high,pz:high});
   move(3,'Thu càng',{x:0,px:0});
 }
 if(!align&&!take)collect();
 move(2,'Hạ chân đáp',{alt:0});
 // Rail faces must reach the offset skids before moving the aircraft.
 move(0.9,'Tiếp cận chân đáp X',{cx:53/115});
 move(1.1,'Căn trái – phải',{cx:1,dx:0});
 move(1.1,'Tiếp cận chân đáp Y',{cy:57/105});
 move(0.9,'Căn trước – sau',{cy:1,dy:0});
 move(1,'Đã về tâm');
 if(take)collect();
 let handoff=Infinity;
 if(!align){
   move(2,'Mở cửa nóc',{door:1});
   move(5,take?'Nâng kiện lên bệ':'Đưa khay lên đỡ',{z:top,pz:top});
   move(2,take?'Bàn giao cho drone':'Nhận kiện');
   handoff=t;
   move(5,'Hạ khay',{z:high,pz:high});
   move(2,'Đóng cửa nóc',{door:0});
 }
 move(2,'Thu thanh đẩy',{cx:0,cy:0});
 move(2,'Rời bệ',{alt:260});
 if(!align){
   move(3,'Đưa khay vào '+slot,{x:side,px:side});
   move(1,'Đặt khay lên gờ',{z:level,pz:level});
   move(1,'Hạ càng',{z:low});
   move(3,'Thu càng',{x:0});
 }
 frames.push({t,label:!take&&!align?'Đã lưu '+slot:'Hoàn tất',...pose});
 return {duration:t, intervals:frames.map(f=>f.t), sample(time){
   time=Math.max(0,Math.min(t,time));
   const i=frames.findIndex(k=>k.t>time);
   const a=i<0?frames.at(-1):frames[i-1],b=i<0?a:frames[i];
   let u=a===b?0:(time-a.t)/(b.t-a.t);u=u*u*(3-2*u);
   const v={label:a.label,align};
   for(const key of Object.keys(pose))v[key]=a[key]+u*(b[key]-a[key]);
   v.carrying=!align&&(take?time>=handoff:time<handoff);
   v.bx=v.carrying?v.dx:v.px;
   v.by=v.carrying?v.dy:0;
   v.bz=v.carrying?1550+v.alt:v.pz+3;
   return v;
 }};
}

export function coordinates(m,v,slot){
 const [x,y,z]=m.p,g=m.g;
 if(m.owner===slot && !v.align)return [725+v.px+m.rel[0],300+m.rel[1],v.pz+m.rel[2]];
 if(g==='T' && !v.align && m.slot===slot)return [570+v.px,170,v.pz];
 if(g==='K')return [575+v.bx,175+v.by,v.bz];
 if(g==='B'||g==='C'||g==='V')return [x+(g==='B'?v.x/2:g==='C'?v.x:0),y,z+v.z-740];
 if(g==='TL'||g==='TR')return [x+(g==='TL'?-220:220)*v.door,y,z];
 if(g==='XL'||g==='XR')return [x+(g==='XL'?115:-115)*v.cx,y,z];
 if(g==='YF'||g==='YB')return [x,y+(g==='YF'?105:-105)*v.cy,z];
 return m.p;
}
