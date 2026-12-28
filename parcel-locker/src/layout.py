from spec import *
from collections import Counter
G=[]
navy='343537';steel='777776';white='F5F2EA';green='A67137';mint='E3D7BF';blue='515E64';red='CD3726';gold='D59C59';alu='BDBDBA';rubber='1F2224'
def add(id,group,pos,size,color,kind='box',**kw):
 assert all(s>0 for s in size)
 G.append(dict(id=id,g=group,p=pos,d=size,c=color,kind=kind,**kw))
def bar(id,group,pos,size,c=steel,th=1.4):
 add(id,group,pos,size,c,'tube',th=th)
def plate(id,group,pos,col,plane='xy'):
 p=parts[id];w,l,h=p['w'],p['h'],p['th']
 add(id,group,pos,{'xy':(w,l,h),'xz':(w,h,l),'yz':(h,w,l)}[plane],col,'plate',plane=plane)
def cyl(id,group,start,d,L,axis='z',c=alu):
 i='xyz'.index(axis);ds=[d]*3;ds[i]=L;p=list(start)
 for k in range(3):
  if k!=i:p[k]-=d/2
 add(id,group,p,ds,c,'cylinder',axis=i)
def block(id,group,x,y,z,w,l,h,c=alu):add(id,group,(x-w/2,y-l/2,z),(w,l,h),c)
def keys(id,group,x,y,z):
 for off in [-100,100]:
  add(id,group,(x+off-3,y-3,z),(6,6,2.5),'98562B','locator')
def cradle(slot,x,z):
 # TPU pads in the nominal seated condition. Inner taper leads the carton in.
 def pad(id,dx,dy,sx,sy,ht,axis,sign):
  rel=(dx,dy,3)
  add(id,'T',(x+dx,300+dy,z+3),(sx,sy,ht),'355C68','pad',owner=slot,rel=rel,axis=axis,sign=sign)
 for u in (-95,55):
  pad('L19',-155,u,5,40,12,0,1)
  pad('L19',150,u,5,40,12,0,-1)
  pad('L19',u,125,40,5,12,1,-1)
  pad('L20',u,-130,40,5,6,1,1)
# Steel frame. Datum Z0 at bottom of recessed foot plates.
for x in (1,1419):
 for y in (6,684):
  bar('F01','F',(x,y,6),(30,30,1444),navy)
for z in (6,1420):
 for y in (6,684):bar('F02','F',(31,y,z),(1388,30,30),navy)
 for x in (1,1419):bar('F03','F',(x,36,z),(30,648,30),navy)
for x in (63,487,963,1387):
 bar('F04','F',(x-15,6,36),(30,30,1384),steel)
for x in (5,1365):
 for y in (4,636):plate('F14','F',(x,y,0),steel)
for x in (0,1449):plate('F10','S',(x,5,5),white,'yz')
for x in (4,726):plate('F11','S',(x,719,5),white,'xz')
bar('F05','F',(710,684,36),(30,30,1384))
plate('F12','P',(490,3,148),navy,'xz')
for x in (32,1018):
 plate('F13','E',(x,662,175),alu,'xz')
 for xx in (x+12,x+348):bar('F06','F',(xx-10,664,36),(20,20,1384),steel,1.2)
block('E20','P',725,1.75,909,190,2.5,120,rubber)
block('E20a','P',725,0.25,925,155,.5,87,'635A4C')
for z,col in ((793,red),(1318,mint)):cyl('E21' if z==793 else 'E22','P',(725,0,z),38,3,'y',col)
for x in [31,1402]:add('F07','S',(x,5,36),(17 if x!=1402 else 17,1,1384),steel)
for x in (78,978):add('F08','S',(x,5,36),(394,1,124),navy)
add('F09','S',(502,5,36),(446,1,112),navy)
# Carcass, ledges and customer doors
for j,x in enumerate(COL):
 for xx in [x-175,x+155]:
  for y in (142,438):bar('L05','L',(xx,y,36),(20,20,1384),steel,1.2)
 for zz in (6,1420):
  for y in (152,448):bar('L06','F',(31 if not j else 985,y-15,zz),(434,30,30))
 plate('L04','L',(x-180,460,145),white,'xz')
 for k,z in enumerate(Z):
  plate('L03','L',(x-180,162,z-192),alu)
  plate('L17','T',(x-155,170,z),'D1C8B5')
  G[-1]['slot']='AB'[j]+str(k+1)
  cradle(G[-1]['slot'],x,z)
  plate('L18','L',(x-155,8,z+6),'B2B5B5')
  keys('L21','L',x,178,z)
  for y in [168,412]:
   bar('L07','L',(x-175,y,z-30),(350,20,30),'777976',1.4)
   for xx in [x-175,x+155]:add('L08','L',(xx,162 if y==168 else 432,z-25),(20,6,20),steel)
  plate('L01' if j==0 else 'L02','D',(x-203,1.5,z-157),white,'xz')
  hx=x+(-197 if not j else 197)
  for z1 in (z-113,z+205):block('L09','D',hx,.75,z1-20,40,1.5,40,steel)
  lx=x+(-1 if j else 1)*185
  block('L10','L',lx,58,z+23,24,44,46,navy)
  block('L11','D',lx,4.5,z+18,24,3,56,green)
  block('L12','D',x,0.75,z+123,70,1.5,31,green)
  block('E30','L',x,449,z+65,35,22,24,blue)
  block('E31','L',lx,50,z+79,18,28,22,red)
  block('E32','L',lx,47,z-7,18,22,20,blue)
  # flanges holding lower partitions; join to the ends of the posts
  for xx in (x-160,x+160):
   for y in [174,426]:block('L13','L',xx,y,z-195,24,24,3,steel)
# Z column and pulley-belt drive
for x in [515,935]:
 bar('Z03','Z',(x-20,582,0),(40,40,1450),navy,3)
 plate('Z02','Z',(x-20,570,40),steel,'xz')
 add('Z04','Z',(x-7.5,555,40),(15,15,1400),alu)
 for q in (-36,36):block('Z05','V',x,548.5,z0-184+q-30.7,34,13,61.4,blue)
for z in (0,1410):
 bar('Z06','Z',(535,597,z),(380,30,40),navy,2)
cyl('Z07','Z',(725,574,10),16,1420)
for id,z,hg in [('Z08',50,25),('Z09',1410,20)]:block(id,'Z',725,574,z,60,43,hg,steel)
block('Z10','V',725,574,z0-212,56,50,56,green)
block('Z11','V',725,545.5,z0-212,56,7,56,steel)
plate('Z01','V',(475,534,z0-264),navy,'xz')
block('MZ','Z',875,574,53,57,57,151,navy)
block('Z12','Z',875,583.5,47,75,79,6,steel)
cyl('MZs','Z',(875,574,14),8,39)
for x in (725,875):cyl('Z13','Z',(x,574,17),32,17,'z',gold)
for y in (557,589):add('Z14','Z',(725,y,18),(150,2,15),rubber)
# The four anchor groups are envelope references. Rail pattern is in DXF.
plate('X01','V',(455,211,z0-209),steel)
for x in [535,915]:block('Z15','V',x,468,z0-259,8,132,50,navy)
for i,(z,g0,g1) in enumerate([(z0-203,'V','B'),(z0-149,'B','C')]):
 for y in (246,354):
  block('X06',g0,725,y,z,40,34,20,steel)
  block('X07',g0,725,y,z+20,61.4,34,13,blue)
  block('X08',g1,725,y,z+33,540,15,15,alu)
 # Y 266..278 leaves 1 mm before the M3 cap heads at Y 279.
 block('X09',g1,725,272,z+29,500,12,19,navy)
 block('MX'+str(i+1),g0,725,309.5,z+1,42,47,42,navy)
 plate('X05',g0,(700,282,z),steel,'xz')
 cyl('XP',g0,(725,266,z+22),18,12,'y',gold)
 cyl('MS',g0,(725,266,z+22),5,20,'y',alu)
 plate(['X02','X03'][i],g1,(455,226,z+48),alu)
# weighing interface
block('X10','C',698,300,z0-95,26,52,59,steel)
block('E33','C',725,300,z0-36,80,13,13,alu)
block('X11','C',752,300,z0-23,26,48,20,green)
plate('X04','C',(X-parts['X04']['w']/2,Y-parts['X04']['h']/2,z0-parts['X04']['th']),mint)
keys('X14','C',X,Y,z0)
for x in [616,834]:
 for y in [250,350]:cyl('X12','C',(x,y,z0-95),10,91,'z',steel)
block('E34','C',800,300,z0-95,40,30,13,green)
# Stored at A2, with the carton floor on top of the removable sheet.
add('BOX','K',(COL[0]-150,175,z0+parts['L17']['th']),BOX,gold,'carton')
# landing deck, conceptual guide reservations
plate('R01','R',(0,-250,1529),white)
for y in [-250,820]:bar('R03','R',(0,y,1499),(1450,30,30),navy)
for x in [0,1420,130,1290]:
 bar('R04','R',(x,-220,1499),(30,1040,30),navy)
 for y in [6,684]:block('R05','R',x+15,y+15,1450,30,30,49,steel)
for x in (499,925):bar('R06','R',(x,112,1509),(26,376,20),steel,2)
for y in [110,470]:bar('R07','R',(525,y,1509),(400,20,20),steel,2)
for j,x in enumerate([618,832]):
 plate('R02','TL' if not j else 'TR',(x-106,120,1486),steel)
 for y in [130,470]:block('R08','TL' if not j else 'TR',x,y,1471,180,21,15,blue)
for y in [130,470]:block('R09','R',725,y,1459,950,15,12,alu)
for x in [242,1208]:cyl('R10','R',(x,161,1460),16,12,'z',gold)
for y in [154,168]:block('R11','R',725,y,1461,966,1.5,9,rubber)
# Motor bodies are outside the hatch swept volume.
block('MD','R',242,161,1477,42,42,47,navy)
for side in (-1,1):
 x=X+side*447.5;g='XL' if side<0 else 'XR'
 bar('R12',g,(x-10,65,1533),(20,470,20),blue,1.2)
 y=Y+side*365;g2='YF' if side<0 else 'YB'
 bar('R13',g2,(205,y-10,1533),(1040,20,20),green,1.2)
 for yy in (75,525):
  block('R14',g,x,yy,1495,44,18,17,blue)
  block('R15',g,x,yy,1512,9,9,21,steel)
  block('R16','R',X+side*390,yy,1480,214,15,15,steel)
 for xx in (215,1235):
  block('R14',g2,xx,y,1495,18,44,17,green)
  block('R15',g2,xx,y,1512,9,9,21,steel)
  block('R16','R',xx,Y+side*312.5,1480,15,214,15,steel)
for y in [75,525]:
 for vv in [y-7,y+7]:block('R17','R',725,vv,1465,980,1.5,9,rubber)
 for xx in [235,1215]:cyl('R18','R',(xx,y,1464),16,11,'z',gold)
for x in (215,1235):
 for xx in (x-7,x+7):block('R19','R',xx,300,1465,1.5,840,9,rubber)
 for yy in (-120,720):cyl('R18','R',(x,yy,1464),16,11,'z',gold)
block('MCX','R',260,18,1479,42,42,47,navy)
block('MCY','R',215,-166,1479,42,42,47,navy)
# Back panel, devices as mounting envelopes
def device(id,x,z,w,d,h,color=navy):add(id,'E',(x,662-d,z),(w,d,h),color)
device('D01',60,1010,109,53,150)
for i in range(5):device('D02',190+i*36,1055,32,38,75,blue)
device('E01',65,818,215,50,115)
device('E02',60,650,160,65,100)
device('E27',240,650,96,45,100,green)
device('E04',60,426,300,143,131,rubber)
device('E05',1060,1020,110,65,100,green)
for i in range(3):device('E06',1050+92*i,885,86,46,78,green)
device('E07',1050,725,255,78,114,red)
device('E08',1060,444,235,114,135,steel)
device('E09',1050,276,197,80,106,white)
for x in (60,1045):
 for z in (604,969):device('E10',x,z,300,16,35,steel)
# Placeholder for Pi in display cover, distinct from Z path.
block('E11','P',725,44,937,86,46,57,green)
for id,p in parts.items():assert sum(1 for d in G if d['id']==id)==p['qty'],id
if __name__=='__main__':print('solids',len(G))


