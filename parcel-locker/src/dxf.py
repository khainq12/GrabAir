from layout import *
from io import StringIO
import ezdxf
from ezdxf.lldxf.tagger import ascii_tags_loader
from ezdxf.lldxf.types import DXFTag
from ezdxf.lldxf.tags import group_tags
from ezdxf.lldxf.tagwriter import TagWriter

# These files contain only flat native entities. Preserve the entity records,
# handles, viewport, linetypes and mm units. Omit unused drawing defaults.
def compact_dxf(doc):
 used={'0'} | {e.dxf.layer for e in doc.modelspace()}
 if set(e.dxftype() for e in doc.modelspace())-{'LWPOLYLINE','CIRCLE','LINE','TEXT'}:
  raise ValueError('Review the DXF dependencies for this new entity type')
 raw=StringIO()
 doc.write(raw)
 raw.seek(0)
 out=StringIO()
 writer=TagWriter(out,dxfversion=doc.dxfversion)
 header={'$ACADVER','$HANDSEED','$DWGCODEPAGE','$INSBASE','$INSUNITS','$MEASUREMENT','$LUNITS','$LUPREC'}
 root=doc.rootdict
 groups=root['ACAD_GROUP']
 for row in group_tags(ascii_tags_loader(raw)):
  kind=row[0].value
  if kind=='SECTION' and row[1].value=='HEADER':
   writer.write_tags(row[:2])
   for entry in group_tags(row[2:],splitcode=9):
    if entry[0].value in header:writer.write_tags(entry)
   continue
  if kind=='SECTION' and row[1].value=='OBJECTS':
   # Only the named object dictionary and empty group directory are needed.
   writer.write_tags(row)
   for obj in (root,groups):
    for code,value in [(0,'DICTIONARY'),(5,obj.dxf.handle),(330,obj.dxf.owner),(100,'AcDbDictionary'),(281,1)]:
     writer.write_tag2(code,value)
    if obj is root:
     writer.write_tag2(3,'ACAD_GROUP')
     writer.write_tag2(350,groups.dxf.handle)
   writer.write_tag2(0,'ENDSEC')
   writer.write_tag2(0,'EOF')
   break
  if kind=='CLASS':continue
  if kind=='TABLE':
   counts={'APPID':1,'LAYER':len(used)}
   if row[1].value in counts:row.set_first(DXFTag(70,counts[row[1].value]))
  elif kind=='LAYER':
   if row.get_first_value(2) not in used:continue
   row.remove_tags({347,390})  # default material and plot style handles
  elif kind=='APPID' and row.get_first_value(2)!='ACAD':continue
  elif kind=='BLOCK_RECORD':
   row.remove_tags({340})  # no custom paper layouts
  writer.write_tags(row)
 return out.getvalue()

def new():
 global doc,m
 doc=ezdxf.new('R2010');doc.units=4;doc.header['$MEASUREMENT']=1
 for n,col in [('CUT',1),('CREASE',5),('TAP_M4',3),('GUIDE',4),('TEXT',7)]:
  doc.layers.add(n,color=col)
 doc.layers.get('GUIDE').dxf.plot=0;doc.layers.get('TEXT').dxf.plot=0
 m=doc.modelspace()
def poly(p,L='CUT'):m.add_lwpolyline(p,close=True,dxfattribs={'layer':L})
def line(p,q,L='GUIDE'):m.add_line(p,q,dxfattribs={'layer':L})
def rect(x,y,w,h,L='CUT'):poly([(x,y),(x+w,y),(x+w,y+h),(x,y+h)],L)
def txt(x,y,s,h=9):m.add_text(s,height=h,dxfattribs={'layer':'TEXT'}).set_placement((x,y))
def slot(x,y):
 x-=23;y-=7;q=.414213562373095
 m.add_lwpolyline([(x+3,y,0),(x+43,y,q),(x+46,y+3,0),(x+46,y+11,q),(x+43,y+14,0),(x+3,y+14,q),(x,y+11,0),(x,y+3,q)],format='xyb',close=True,dxfattribs={'layer':'CUT'})
def save(n):
 p=(OUT.parent/'BOX/CAD' if n=='BOX' else DX)/(n+'.dxf');doc.set_modelspace_vport(height=max(520,doc.modelspace().__len__()*4),center=(400,220))
 if n in parts:doc.set_modelspace_vport(height=max(parts[n]['w'],parts[n]['h'])*1.3,center=(parts[n]['w']/2,parts[n]['h']/2))
 elif n=='BOX':doc.set_modelspace_vport(height=790,center=(560,220))
 else:doc.set_modelspace_vport(height=2240,center=(1610,745))
 data=compact_dxf(doc)
 d=ezdxf.read(StringIO(data))
 audit=d.audit()
 assert not audit.errors and not audit.fixes and d.units==4 and d.dxfversion==doc.dxfversion,n
 assert len(d.modelspace())==len(m),n
 p.write_text(data,encoding='ascii',newline='\n')
new();poly(outline())
for x,y,Xe,Ye in creases():line((x,y),(Xe,Ye),'CREASE')
for x,y in slots:slot(x,y)
save('BOX')
for code,p in parts.items():
 new();poly(rectangle(p['w'],p['h']))
 for x,y,d in p['holes']:
  assert x>d/2 and y>d/2 and p['w']-x>d/2 and p['h']-y>d/2,(code,x,y)
  m.add_circle((x,y),d/2,dxfattribs={'layer':'TAP_M4' if d==3.3 else 'CUT'})
 for x,y,w,h in p['windows']:rect(x,y,w,h)
 save(code)
new();rect(0,0,W,H,'GUIDE');rect(0,H,W,80,'GUIDE')
for x in COL:
 for z in Z:
  rect(x-203,z-157,406,406,'GUIDE');rect(x-155,z,310,3,'GUIDE');rect(x-150,z+3,300,200,'GUIDE')
  txt(x-42,z+63,('A' if x==275 else 'B')+str(Z.index(z)+1),34)
rect(490,148,470,1270,'GUIDE');rect(645,923,160,92,'GUIDE')
txt(40,-60,'FRONT   1450 x 1450   |   Z = 320 / 740 / 1160',26)
rect(1750,0,1450,1100,'GUIDE');rect(1750,130,1450,720,'GUIDE')
rect(2275,380,400,340,'GUIDE');rect(2325,425,300,250,'GUIDE')
for u,v,w,h in parts['R01']['windows'][1:]:rect(1750+u,v,w,h,'GUIDE')
for s in [-1,1]:
 rect(2475+s*447.5-10,315,20,470,'GUIDE');rect(1955,540+s*365,1040,20,'GUIDE')
txt(1750,-60,'TOP   1450 x 1100   |   HATCH 400 x 340',26)
txt(20,1650,'GA06 / R0    LAYOUT ONLY    mm    NO CUT',36)
doc.layers.get('GUIDE').dxf.plot=1;doc.layers.get('TEXT').dxf.plot=1
save('GA06-Views')
print(len(list(DX.glob('*.dxf'))),'DXF checked')

