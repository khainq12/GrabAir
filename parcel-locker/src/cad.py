from layout import *
from hardware import screws
import os
from OCP.gp import gp_Pnt,gp_Dir,gp_Ax2,gp_Vec,gp_Trsf
from OCP.TopoDS import TopoDS_Compound
from OCP.BRep import BRep_Builder
from OCP.BRepPrimAPI import BRepPrimAPI_MakeBox,BRepPrimAPI_MakeCylinder
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.BRepCheck import BRepCheck_Analyzer
from OCP.TopLoc import TopLoc_Location
from OCP.XCAFDoc import XCAFDoc_DocumentTool as T,XCAFDoc_ColorType
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString as S
from OCP.TDataStd import TDataStd_Name as N
from OCP.STEPCAFControl import STEPCAFControl_Writer
from OCP.STEPControl import STEPControl_AsIs,STEPControl_Reader
from OCP.BRepMesh import BRepMesh_IncrementalMesh
from OCP.StlAPI import StlAPI_Writer
from OCP.Quantity import Quantity_Color,Quantity_TOC_RGB
from OCP.IFSelect import IFSelect_RetDone
def cube(d,p=(0,0,0)):return BRepPrimAPI_MakeBox(gp_Pnt(*p),*d).Shape()
def dr(i):
 q=[0,0,0];q[i]=1;return gp_Dir(*q)
def cyl3(i,p,r,l):return BRepPrimAPI_MakeCylinder(gp_Ax2(gp_Pnt(*p),dr(i)),r,l).Shape()
def cut(o,tools):
 if not tools:return o
 b=BRep_Builder();s=TopoDS_Compound();b.MakeCompound(s)
 for k in tools:b.Add(s,k)
 q=BRepAlgoAPI_Cut(o,s);assert q.IsDone();return q.Shape()
def solid(m):
 d=m['d'];id=m['id'];kind=m['kind']
 if kind=='locator':
  from OCP.BRepPrimAPI import BRepPrimAPI_MakeCone
  from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
  lead=BRepPrimAPI_MakeCone(gp_Ax2(gp_Pnt(3,3,1),dr(2)),3,1.5,1.5).Shape()
  return BRepAlgoAPI_Fuse(cyl3(2,(3,3,0),3,1),lead).Shape()
 if kind=='pad':
  from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
  from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
  axis=m['axis'];height=d[2]
  wire=BRepBuilderAPI_MakePolygon()
  for w,z in [(0,0),(5,0),(5,height-4),(1,height),(0,height)]:
   pt=[0,0,z];pt[axis]=w if m['sign']==1 else 5-w
   wire.Add(gp_Pnt(*pt))
  wire.Close();step=[0,0,0];step[1-axis]=40
  return BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire.Wire()).Face(),gp_Vec(*step)).Shape()
 if kind=='bolt':
  from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
  from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon, BRepBuilderAPI_MakeFace
  from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
  ax=m['axis'];t0=m['size'];sg=m['sign'];rad=d[(ax+1)%3]/2;L=d[ax]-t0;v=[rad]*3;v[ax]=t0 if sg==1 else 0
  stem=cyl3(ax,v,t0/2,L);v[ax]=0 if sg==1 else L
  h=cyl3(ax,v,rad,t0);o=BRepAlgoAPI_Fuse(stem,h).Shape()
  poly=BRepBuilderAPI_MakePolygon()
  for step in range(6):
   pt=list(v);pt[ax]=-1 if sg==1 else L+t0+1
   for j in [1,2]:pt[(ax+j)%3]+=({3:2.5,4:3,5:4,6:5}[t0]/math.sqrt(3))*math.cos(step*math.pi/3+(j-1)*math.pi/2)
   poly.Add(gp_Pnt(*pt))
  poly.Close();u=[0]*3;u[ax]=sg*(1+t0*.5)
  return cut(o,[BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(poly.Wire()).Face(),gp_Vec(*u)).Shape()])
 if kind=='cylinder':
  i=m['axis'];p=[k/2 for k in d];p[i]=0
  r=d[(i+1)%3]/2
  if id=='Z07':
   # Layout assumption only: match the provisional 10 mm pulley bore below BK12.
   from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
   return BRepAlgoAPI_Fuse(cyl3(2,p,5,35),cyl3(2,(8,8,35),8,d[2]-35)).Shape()
  obj=cyl3(i,p,r,d[i])
  if id in ['XP','Z13']:
   hole=2.5 if id=='XP' else (5 if m['p'][0]<800 else 4);p[i]=-1;obj=cut(obj,[cyl3(i,p,hole,d[i]+2)])
  return obj
 o=cube(d)
 if id=='X06':
  # The centre relief clears the end of the central M4 rail screw on X02.
  return cut(o,[cyl3(2,(x,y,-1),2.25,d[2]+2) for x in (7,33) for y in (4,30)] +
             [cyl3(2,(20,17,-1),3,2.5)])
 if kind=='plate':
  k=parts[id];axes={'xy':(0,1,2),'xz':(0,2,1),'yz':(1,2,0)}[m['plane']];i=axes[2]
  def loc(*uvw):
   q=[0]*3
   for a,f in zip(axes,uvw):q[a]=f
   return q
  return cut(o,[cyl3(i,loc(x,y,-1),D/2,k['th']+2) for x,y,D in k['holes']]+[cube(loc(w,h,k['th']+2),loc(x,y,-1)) for x,y,w,h in k['windows']])
 if kind=='tube':
  i=d.index(max(d));u=m['th'];return cut(o,[cube([d[j]+2 if i==j else d[j]-2*u for j in range(3)],[-1 if i==j else u for j in range(3)])])
 if kind=='carton':
  from OCP.BRepBuilderAPI import BRepBuilderAPI_MakePolygon,BRepBuilderAPI_MakeFace
  from OCP.BRepPrimAPI import BRepPrimAPI_MakePrism
  from OCP.BRepAlgoAPI import BRepAlgoAPI_Fuse
  o=cut(o,[cube([d[0]-2*t,d[1]-2*t,d[2]-t+1],(t,t,-1))])
  for depth,points,dz in folded_floor():
   wire=BRepBuilderAPI_MakePolygon()
   for px,py in points:wire.Add(gp_Pnt(px,py,depth))
   wire.Close()
   fl=BRepPrimAPI_MakePrism(BRepBuilderAPI_MakeFace(wire.Wire()).Face(),gp_Vec(0,0,dz)).Shape()
   o=BRepAlgoAPI_Fuse(o,fl).Shape()
  y=d[1]/2-slotW/2;z=slotZ-slotH/2;r=slotR
  for p,q in [((-1,y+r,z),(d[0]+2,slotW-2*r,slotH)),((-1,y,z+r),(d[0]+2,slotW,slotH-2*r))]:o=cut(o,[cube(q,p)])
  for yy in (y+r,y+slotW-r):
   for zz in (z+r,z+slotH-r):o=cut(o,[cyl3(0,(-1,yy,zz),r,d[0]+2)])
  return o
 if id in ['Z08','Z09','Z10']:return cut(o,[cyl3(2,[d[0]/2,d[1]/2,-1],8.1,d[2]+2)])
 if id=='Z12':return cut(o,[cyl3(2,[d[0]/2,d[1]/2-9.5,-1],20,8)])
 return o
def export_stl(step):
 # Mesh the released STEP in its original mm coordinate system, including every instance.
 reader=STEPControl_Reader()
 if reader.ReadFile(str(step))!=IFSelect_RetDone or not reader.TransferRoots():
  raise ValueError(f'Cannot load {step}')
 shape=reader.OneShape()
 distance,angle=(0.01,0.12) if step.stem=='BOX' else (0.025,0.29)
 if not BRepMesh_IncrementalMesh(shape,distance,False,angle,True).IsDone():
  raise RuntimeError(f'Meshing failed for {step}')
 stl=step.with_suffix('.stl')
 writer=StlAPI_Writer()
 writer.ASCIIMode=False
 if not writer.Write(shape,str(stl)):
  raise OSError(f'Cannot write {stl}')

def write(objs,name,single=False):
 doc=TDocStd_Document(S('BinXCAF')); st=T.ShapeTool_s(doc.Main()); ct=T.ColorTool_s(doc.Main()); root=st.NewShape()
 N.Set_s(root,S(name));labels={};nums=Counter()
 for m in objs:
  id=m['id'];k=(id,tuple(m['d']),m['c'],m.get('axis'),m.get('sign'),m['kind'],m['p'][0] if id=='Z13' else 0)
  if k not in labels:
   o=solid(m);assert BRepCheck_Analyzer(o).IsValid(),id
   l=st.AddShape(o,False);labels[k]=l
   N.Set_s(l,S('GA06-'+id))
   rgb=tuple((int(m['c'][i:i+2],16)/255.)**2.2 for i in (0,2,4))
   ct.SetColor(l,Quantity_Color(*rgb,Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorGen)
  tr=gp_Trsf();tr.SetTranslation(gp_Vec(*(m['p'] if not single else [0,0,0])))
  comp=st.AddComponent(root,labels[k],TopLoc_Location(tr));nums[id]+=1;N.Set_s(comp,S(m['g']+'-'+id+'-'+str(nums[id]).zfill(2)))
 st.UpdateAssemblies();wr=STEPCAFControl_Writer();wr.SetColorMode(True);wr.SetNameMode(True)
 step=(OUT.parent/'BOX/CAD' if name=='BOX' else OUT)/(name+'.step')
 if not wr.Transfer(doc,STEPControl_AsIs) or wr.Write(str(step))!=IFSelect_RetDone:
  raise OSError(f'Cannot write {step}')
 export_stl(step)
 print(name,len(objs),len(labels),flush=True)
if __name__=='__main__':
 write([m for m in G if m['id']=='BOX'],'BOX',True)
 bolts=screws(G);print('Fasteners',len(bolts),Counter(b['id'] for b in bolts))
 write(G+bolts,'GA06-Assembly')
 load=[dict(m,p=(m['p'][0]+X-COL[0],*m['p'][1:])) for m in G
       if m['g']=='K' or m.get('slot')=='A2' or m.get('owner')=='A2']
 write([m for m in G if m['g'] in ['Z','V','B','C']]+load,'GA06-Lift')
 (Path('model.json')).write_text(json.dumps(dict(parts=parts,items=G+bolts,maxParcelG=MAX_PARCEL_G,floor=folded_floor(),blank=blank()),ensure_ascii=False),encoding='utf8')

