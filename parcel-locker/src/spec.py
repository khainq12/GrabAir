from pathlib import Path
import math,json
OUT=Path(__file__).resolve().parent.parent/'cad'
OUT.mkdir(exist_ok=True,parents=True)
DX=OUT/'DXF'; DX.mkdir(exist_ok=True)
W,D,H=1450,720,1450
X,Y=725,300
BOX=(300,250,200)
# Gross parcel mass includes the carton and all packaging. Tray mass is separate.
MAX_PARCEL_G=2500
LOAD_CELL_G=5000
COL=[275,1175];Z=[1160,740,320]; z0=740
ROOF=1530;HANDOFF=1550
slotW,slotH,slotR=46,14,3
slotZ=145
# Carton corrugated stock; fold trial before tooling
t=3; a,b,h=[l-t for l in BOX];g=35; flap=123
folds=[g,g+a,g+a+b,g+2*a+b,g+2*a+2*b]
bottom=173;top=bottom+h
netW=folds[-1];netH=top+flap
# Manual tuck. Bottom hinges staggered by the board thickness, dimensions in mm.
floor_z=(2*t,t,0,t)
tab_x=(105.5,191.5)
knee=124
knuckle=knee+3*t+1  # nominal 1 mm clearance over three layers
def floor_flaps():
 front=[(2,0),(5,136),(21,156),(95,156),(100.5,120),(196.5,120),(202,156),(276,156),(290,136),(295,0)]
 right=[(2,0),(2,10),(92,102),(100,105.5),(158,105.5),(183,91),(245,16),(245,0)]
 rear=[(2,0),(2,7),(87,110),(95,120),(99,123),(103,124),(105.5,124),(105.5,134),(105.5,165),(115.5,173),(181.5,173),(191.5,165),(191.5,134),(191.5,124),(194,124),(198,123),(202,120),(210,110),(295,7),(295,0)]
 left=[(b-u,v) for u,v in reversed(right)]
 left[-1]=(b,0)
 return front,right,rear,left
def folded_floor():
 # Solid folded layers on the inner footprint. Fold radii are not modelled.
 maps=[lambda u,v:(u,v),lambda u,v:(a-v,u),lambda u,v:(a-u,b-v),lambda u,v:(v,b-u)]
 def fit(points):return [(t+x*(BOX[0]-2*t)/a,t+y*(BOX[1]-2*t)/b) for x,y in points]
 fs=list(floor_flaps());f=fs[2];fs[2]=f[:7]+f[13:]
 layers=[(z,fit([fn(u,v) for u,v in fl]),t) for fn,fl,z in zip(maps,fs,floor_z)]
 def tail(points):return fit([maps[2](u,v) for u,v in points])
 x0,x1=tab_x
 layers.append((t,tail([(x0,knee-t),(x1,knee-t),(x1,knee),(x0,knee)]),knuckle-knee-t))
 tip=[(x,knee+d-knuckle) for x,d in f[8:12]]
 layers.append((knuckle-knee,tail([(x0,knee-t)]+tip+[(x1,knee-t)]),t))
 return layers
def outline():
 p=[(0,bottom+16),(g,bottom+10),(g,bottom+6)]
 for off,fl,z in zip(folds,floor_flaps(),floor_z):
  p.extend((off+u,bottom+z-v) for u,v in fl)
  if off!=folds[-2]:
   x=off+(a if off in (folds[0],folds[2]) else b)
   p.extend([(x-2,bottom+6),(x+2,bottom+6)])
 p=[v for i,v in enumerate(p) if not i or v!=p[i-1]]
 p.append((netW,top-t))
 for x,y in reversed(list(zip(folds,folds[1:]))):
  p.extend([(y-2,top-t),(y-2,netH),(x+2,netH),(x+2,top-t)])
 return p+[(g,top-t),(g,top-7),(0,top-13)]
slots=[((folds[i]+folds[i+1])/2,bottom+slotZ-t/2) for i in [1,3]]
def creases():
 # The glue joint stops short of the lids. On the short sides the scores
 # sit one thickness lower so both lengths of lid close on parallel planes.
 scores=[(g,bottom+10,g,top-7)]+[(x,bottom+6,x,top-t) for x in folds[1:-1]]
 for i,(left,right) in enumerate(zip(folds,folds[1:])):
  lo=bottom+floor_z[i]
  hi=top-(t if i%2 else 0)
  scores.append((left+2,lo,right if i==3 else right-2,lo))
  scores.append((left+2,hi,right-2,hi))
 return scores+[(folds[2]+tab_x[0],bottom-d,folds[2]+tab_x[1],bottom-d) for d in (knee,knuckle)]
def blank():
 return dict(a=a,b=b,h=h,g=g,t=t,flap=flap,floor_z=floor_z,flaps=floor_flaps(),
             knee=knee,knuckle=knuckle,tab=tab_x,slot=[slotW,slotH,slotR,slotZ-t/2])
def rectangle(w,h):return [(0,0),(w,0),(w,h),(0,h)]
def grid(xs,ys,d):return [(x,y,d) for x in xs for y in ys]
# units mm. Panel viewed from face, lower left datum
parts={}
def flat(code,title,w,h,th,qty,material,holes=[],windows=[],hold=''):
 parts[code]=dict(id=code,title=title,w=w,h=h,th=th,qty=qty,material=material,holes=holes,windows=windows,hold=hold)
flat('F10','Ốp hông',710,1440,1,2,'Thép sơn',grid([14,696],[20,300,580,860,1140,1420],5.5))
flat('F11','Nắp lưng',720,1440,1,2,'Thép sơn',grid([10,710],[20,300,580,860,1140,1420],5.5),[], 'Cửa gió và lọc bụi theo quạt thực')
flat('F12','Mặt điều khiển',470,1270,2,1,'Nhôm',grid([12,458],[20,325,635,945,1250],5.5)+[(235,645,22.5),(235,1170,22.5)],[(155,775,160,92)],'Kiểm mặt hiển thị, tai gá và độ sâu nút')
flat('F13','Tấm gá điện',360,1050,2,2,'Thép sơn',grid([12,348],[15,355,695,1035],6.6),[], 'Chỉ có lỗ treo, lấy dấu thiết bị sau khi nhận')
for i in [0,1]:
 holes=grid([18 if i==0 else 388],[32,56,350,374],4.5)+grid([388 if i==0 else 18],[188,218],4.5)
 flat(['L01','L02'][i],'Cánh '+['A','B'][i],406,406,1.5,3,'Thép sơn',holes,[], 'Kiểm mẫu bản lề và ngàm, gia cường mặt sau')
flat('L03','Đáy phân tầng',360,276,1,6,'Thép sơn',grid([20,340],[12,264],4.5))
flat('L17','Khay rời',310,260,3,6,'Nhôm',[(55,u,6.6) for u in (8,130)],
 [(250.7,u-3.3,8.6,6.6) for u in (8,130)],
 'Hai cặp lỗ tròn và rãnh. Hàng Y8 ăn chốt ngăn, Y130 ăn chốt càng. Kiểm sai số tâm và bì thực tế.')
flat('L18','Tấm đỡ từ cửa tới khay',310,158,3,6,'Thép sơn',hold='Hàn cạnh vào hai trụ trước L05. Mép trong cách khay 4 mm. Bo tù cạnh sau cắt.')
flat('L04','Vách lưng các ngăn',360,1260,1,2,'Thép sơn',grid([20,340],[15,420,840,1245],4.5))
flat('R01','Mặt bệ đáp',1450,1100,1,1,'Inox 304',grid([15,1435],[15,282.5,550,817.5,1085],6.6)+grid([299,583,867,1151],[15,1085],6.6),
 [(525,380,400,340)]+[(u,v,148,12) for u in [261,1041] for v in [319,769]]+[(u,v,12,138) for u in [209,1229] for v in [169,793]],'Khe truyền động cần chắn, rà vị trí tay đẩy')
flat('R02','Lá cửa nóc',212,360,2,2,'Inox 304',grid([30,182],[10,350],4.5),[], 'Kiểm gá trượt, gấp gân riêng nếu thử võng không đạt')
flat('Z01','Bản lưng bàn nâng',500,160,8,1,'Al 6061',grid([27,53,447,473],[21,47,93,119],4.5),[],'Gá đai ốc giữa và gân theo gá thực')
flat('X01','Bệ cố định A',540,323,6,1,'Al 6061',grid([257,283],[16,42,136,162],4.5),[],'Lỗ định vị con trượt, chưa khoan gá động cơ')
flat('X02','Bàn trung gian B',540,148,6,1,'Al 6061',grid([30+60*i for i in range(9)],[14,134],3.3)+grid([257,283],[1,27,121,147],4.5),[],'Taro M4 ray. Xem phương án bệ giãn ở bản vẽ')
flat('X03','Bàn cuối C',540,148,6,1,'Al 6061',grid([30+60*i for i in range(9)],[14,134],3.3),[],'Taro M4, lỗ đế cân theo cụm thật')
flat('X04','Mặt càng nâng và cân',300,204,3,1,'Al 6061',[],[],'Đỡ dưới khay L17. Phủ 81,6% đáy hộp khi đúng tâm. Lỗ gá theo đầu tự do load cell.')
flat('Z02','Đế ren ray Z',40,1400,12,2,'Thép phay',grid([20],[10+60*i for i in range(24)],3.3),[], 'Taro M4, khoan sau phay chuẩn lắp')
flat('X05','Tấm gá động cơ 42',50,48,4,2,'Al 6061',grid([9.5,40.5],[6.5,37.5],3.5)+[(25,22,23)],[],'Kiểm bích và trục trước khi khoan')
flat('F14','Bản chân đế',80,80,6,4,'Thép',[(40,40,13.5)],[], 'Chưa xác định neo nền')
# Correct edge distances for both moving blocks: rail groups on 108 mm centres.
for k in ('X01','X02','X03'):
 p=parts[k]
 p['holes']=(grid([30+60*i for i in range(9)],[20,128],3.3) if k!='X01' else [])+(grid([257,283],[7,33,115,141] if k=='X02' else [22,48,130,156],4.5) if k!='X03' else [])




(OUT.parent/'BOX/CAD').mkdir(exist_ok=True,parents=True)
