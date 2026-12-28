from spec import *
# Rows: installation, spec, points, screws / point, washers / bolt, nuts / bolt and pairing.
joins=[]
def j(assembly,spec,n,k,w=0,nut='',method='Gá mẫu',note='Kiểm tra chiều dày cụm và ren trước khi mua.'):
 joins.append([assembly,spec,n,k,w,nut,method,note])
for name,loc,qty,k in [('F10','Ốp hông',2,12),('F11','Tấm lưng',2,12),('F12','Mặt thao tác',1,10)]:
 j(name+' · '+loc,'M5×12',qty,k,1,'Rút','DXF','Tán rút trên khung, giữ tháo được. Kiểm tra vị trí trụ.')
j('F13 · Tấm gá điện','M6×16',2,8,1,'Rút','DXF')
j('L01/02 · Bản lề phía cửa','M4×12',12,2,2,'Hãm','DXF','2 lỗ/cánh bản lề. Kiểm chiều mở, giữ vít không vướng gioăng.')
j('L09 · Bản lề phía khung','M4×12',12,2,1,'Rút')
j('L11 · Ngàm trên cánh','M4×12',6,2,2,'Hãm','DXF')
j('L10 · Thân khóa và gá','M4×16',6,2,2,'Hãm')
j('L03 · Đáy ngăn','M4×12',6,4,2,'Hãm','DXF')
j('L04 · Lưng dãy','M4×12',2,8,1,'Rút','DXF')
j('Z04 · Ray Z lên Z02','M4×20',2,24,0,'','DXF','DIN 912. Đầu trụ chìm trong hốc ray. Đế ren dày 12.')
j('Z01 · Bàn lên HGH15CA','M4×12',4,4,0,'','DXF','Qua tấm 8, còn 4 mm ren. Kiểm chiều sâu 5 mm.')
j('Z02 · Bản ren lên trụ','M6×25',2,8,1,'Rút',note='Bổ sung 8 lỗ mỗi thanh, lệch đường tâm ray, rà độ thẳng.')
j('Z08/09 · Gối BK/BF','M6×30',2,4,1,'Thường')
j('Z10 · Bích đai ốc bi','M5×16',1,6,1)
j('Z11 · Gá đai ốc lên bản lưng','M6×20',1,4,1)
j('MZ · Động cơ 57 vào Z12','M5×20',1,4,2,'Hãm')
j('Z12 · Gá động cơ lên đà','M6×20',1,4,1,'Thường')
j('Z15 · Gân L liên kết A và Z01','M6×20',2,6,1,'Hãm')
j('X08 · Ray X dưới B và C','M4×16',4,9,0,'','DXF','Lỗ 3,3 taro M4. Rà chiều nhô đầu ren trên tấm 6 trước khi trượt.')
j('X01/02 · Con trượt qua đệm','M4×30',4,4,0,'','DXF','Qua tấm 6 và đệm 20, còn 4 mm ren.')
j('MX1/2 · Động cơ vào X05','M3×8',2,4,0,'','DXF','Tấm 4, còn 4 mm ren. Xác nhận ren động cơ.')
j('X05 · Gá vào tầng A/B','M4×10',2,2,1)
j('X09 · Thanh răng vào bàn','M4×16',2,6,1)
j('X10 · Đế lực cố định','M5×16',1,4,1)
j('E33 · Đầu cố định của cân','M5×20',1,2,1,note='Mã ren tạm, chưa có bản vẽ cảm biến thực.')
j('E33 · Đầu tự do của cân','M4×16',1,2,1,note='Kiểm tra lỗ bắt đúng đầu, không khóa đường biến dạng.')
j('X04 · Khay cân lên X11','M4×10',1,4,1)
j('X12 · Chặn quá hành trình','M6×25',4,1,0,'Thường',note='Vít chỉnh và ê-cu hãm trên 4 trụ, khoảng hở theo tải thử.')
j('R01 · Bệ inox lên khung','M6×16',1,18,1,'Rút','DXF','Bổ sung vòng cách nếu cần, kiểm bề mặt chân drone.')
j('R02 · Hai lá lên bàn trượt','M4×12',2,4,1,'','DXF')
j('R09 · Dẫn hướng cửa','M4×16',2,8,0)
j('R16 · Dẫn hướng thanh đẩy','M4×16',8,4,0)
j('R15 · Liên kết thanh và xe','M4×12',8,4,1)
j('MD, MCX, MCY · Động cơ mái','M3×8',3,4,0)
j('Gá 3 động cơ mái','M5×16',3,4,1,'Hãm')
j('R10/18 · Trục puly hồi','M5×30',5,1,2,'Hãm')
j('R21 · Kẹp đai','M3×12',10,2,1,'Hãm')
j('R22 · Ổ trục đồng bộ','M5×20',4,2,1,'Hãm')
j('E30/35 · Cảm biến kiện','M3×12',7,2,1,'Hãm')
j('E31/32/36 · Công tắc cơ','M3×16',34,2,1,'Hãm')
j('D01 · Driver nâng','M4×12',1,4,1,'Hãm')
j('D03 · Đế cắm driver phụ','M3×8',5,4,0,note='Trụ đồng ren trong. Không bắt vít xuyên bo DRV8825.')
j('E05/06/34 · Bo điều khiển','M3×8',5,4,0)
j('E11 · Pi 4','M2.5×6',1,4,0)
j('E20 · Màn hình vào gá','M3×8',1,4,1)
j('E01/02/03 · Bộ nguồn','M4×10',3,4,1,note='Kiểm chiều sâu ren cho phép của từng bộ nguồn.')
j('E10 · Ray DIN','M5×12',4,2,1,'Hãm')
j('Tấm chặn UPS và bộ phát','M5×16',2,4,1,'Hãm')
j('Quạt và lưới','M4×35',2,4,2,'Hãm')
j('Đầu xích dẫn cáp','M4×12',6,2,1,'Hãm')
j('Ốp che và nẹp dây','M4×12',8,3,1,'Rút')
j('Tiếp địa cửa và tấm tháo','M5×16',12,2,1,'Răng',note='Mỗi đầu bấm dùng một cọc riêng. Kiểm liên tục PE.')
# Fastener illustrations on identified patterns only.
def screws(G):
 result=[]
 for m in G:
  id=m['id'];p=m['p'];d=m['d']
  if id not in ['F10','F11','F12','F13','L01','L02','L03','L04','R01','R02','Z01','Z02','X01','X02','X03','X05']:continue
  for a,b,D in parts[id]['holes']:
   if D>7:continue
   pl=m['plane'];axis={'xy':2,'xz':1,'yz':0}[pl]
   coords={'xy':[a,b,0],'xz':[a,0,b],'yz':[0,a,b]}[pl]
   x=[p[k]+coords[k] for k in range(3)];sign=1
   size,L={3.3:(4,16),3.5:(3,8),4.5:(4,12),5.5:(5,12),6.6:(6,16)}[D]
   if id=='Z02':x[1]-=9.7;L=20
   elif id in ('X01','X02','X03'):
    if D==3.3:x[2]-=9.7
    else:L=30
   elif id=='F10' and p[0]!=0 or id in ['F11','L03','L04','R01','R02']:
    sign=-1;x[axis]+=d[axis]
   head={3:5.5,4:7,5:8.5,6:10}[size]
   s=[head]*3;s[axis]=L+size
   loc=[x[k]-head/2 if k!=axis else x[k]-(size if sign==1 else L) for k in range(3)]
   result.append(dict(id='M%dX%d'%(size,L),g=m['g'],p=loc,d=s,c='798590',kind='bolt',axis=axis,sign=sign,size=size,host=id))
 return result

