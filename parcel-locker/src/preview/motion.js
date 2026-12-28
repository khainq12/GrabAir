// Piecewise rigid poses in mm. Only the selected compartment participates.
export function track(slot, mode) {
 const level=[1160,740,320][Number(slot[1])-1],side=slot[0]==='A'?-450:450;
 const take=mode==='dispatch', align=mode==='center';
 const start=take?level-8:740;
 // seconds, lift, forks, box X, box Z, hatch, X bars, Y bars, skids above deck
 const k=[
 [0,start,0,take?side:0,take?level:1810,0,0,0,260,'Hạ chân đáp'],
 [2,start,0,take?side:0,take?level:1550,0,0,0,0,'Căn trái – phải'],
 [4,start,0,take?side:0,take?level:1550,0,1,0,0,'Căn trước – sau'],
 [6,start,0,take?side:0,take?level:1550,0,1,1,0,'Đã về tâm']
 ];
 if(align){
   k.push([8,start,0,0,1550,0,1,1,0,'Thu thanh đẩy'],[10,start,0,0,1550,0,0,0,0,'Rời bệ'],[12,start,0,0,1810,0,0,0,260,'Hoàn tất']);
 }else if(take){
   k.push([7,start,0,side,level,0,1,1,0,'Đưa càng vào '+slot],[10,start,side,side,level,0,1,1,0,'Nâng khỏi gờ'],
    [11,level,side,side,level,0,1,1,0,'Nâng khỏi gờ'],[12,level+8,side,side,level+8,0,1,1,0,'Thu càng'],
    [15,level+8,0,0,level+8,0,1,1,0,'Mở cửa nóc'],[17,level+8,0,0,level+8,1,1,1,0,'Nâng kiện lên bệ'],
    [22,1550,0,0,1550,1,1,1,0,'Bàn giao cho drone'],[24,1550,0,0,1550,1,1,1,0,'Hạ khay'],
    [28,740,0,0,1550,1,1,1,0,'Đóng cửa nóc'],[30,740,0,0,1550,0,1,1,0,'Thu thanh đẩy'],
    [32,740,0,0,1550,0,0,0,0,'Rời bệ'],[34,740,0,0,1810,0,0,0,260,'Hoàn tất']);
 }else{
   k.push([7,740,0,0,1550,0,1,1,0,'Mở cửa nóc'],[9,740,0,0,1550,1,1,1,0,'Đưa khay lên đỡ'],
    [13,1550,0,0,1550,1,1,1,0,'Nhận kiện'],[15,1550,0,0,1550,1,1,1,0,'Hạ kiện'],
    [20,level+8,0,0,level+8,1,1,1,0,'Đóng cửa nóc'],[22,level+8,0,0,level+8,0,1,1,0,'Thu thanh đẩy'],
    [24,level+8,0,0,level+8,0,0,0,0,'Rời bệ'],[26,level+8,0,0,level+8,0,0,0,260,'Đưa kiện vào '+slot],
    [29,level+8,side,side,level+8,0,0,0,260,'Đặt lên gờ'],[30,level,side,side,level,0,0,0,260,'Hạ càng'],
    [31,level-8,side,side,level,0,0,0,260,'Thu càng'],[34,level-8,0,side,level,0,0,0,260,'Đã lưu '+slot]);
 }
 const duration=k[k.length-1][0];
 return {duration, sample(t){
   const i=k.findIndex(row=>row[0]>t);
   const a=i<0?k.at(-1):k[Math.max(i-1,0)],b=i<0?a:k[i];
   let u=a===b?0:(t-a[0])/(b[0]-a[0]);u=u*u*(3-2*u);
   const [z,x,bx,bz,door,cx,cy,alt]=a.slice(1,9).map((v,j)=>v+u*(b[j+1]-v));
   const landed=t<6, dx=landed?62*(1-cx):0,dy=landed?-48*(1-cy):0;
   const carrying=!align&&(take?t>=24:t<15);
   return {z,x,bx:bx+(carrying?dx:0),by:carrying?dy:0,bz,door,cx,cy,alt,dx,dy,align,label:a[9]};
 }};
}
