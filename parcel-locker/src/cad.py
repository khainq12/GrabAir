from layout import *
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
from OCP.STEPControl import STEPControl_AsIs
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
 if kind=='cylinder':
  i=m['axis'];p=[k/2 for k in d];p[i]=0
  r=d[(i+1)%3]/2
  obj=cyl3(i,p,r,d[i])
  if id in ['XP','Z13']:
   hole=2.5 if id=='XP' else (5 if m['p'][0]<800 else 4);p[i]=-1;obj=cut(obj,[cyl3(i,p,hole,d[i]+2)])
  return obj
 o=cube(d)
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
  o=cut(o,[cube([v-2*t for v in d],(t,t,t))]);y=d[1]/2-slotW/2;z=slotZ-slotH/2;r=slotR
  for p,q in [((-1,y+r,z),(d[0]+2,slotW-2*r,slotH)),((-1,y,z+r),(d[0]+2,slotW,slotH-2*r))]:o=cut(o,[cube(q,p)])
  for yy in (y+r,y+slotW-r):
   for zz in (z+r,z+slotH-r):o=cut(o,[cyl3(0,(-1,yy,zz),r,d[0]+2)])
  return o
 if id in ['Z08','Z09','Z10']:return cut(o,[cyl3(2,[d[0]/2,d[1]/2,-1],8.1,d[2]+2)])
 if id=='Z12':return cut(o,[cyl3(2,[d[0]/2,d[1]/2-9.5,-1],20,8)])
 return o
def write(objs,name,single=False):
 doc=TDocStd_Document(S('BinXCAF')); st=T.ShapeTool_s(doc.Main()); ct=T.ColorTool_s(doc.Main()); root=st.NewShape()
 N.Set_s(root,S(name));labels={};nums=Counter()
 for m in objs:
  id=m['id'];k=(id,tuple(m['d']),m['c'],m.get('axis'),m['kind'],m['p'][0] if id=='Z13' else 0)
  if k not in labels:
   o=solid(m);assert BRepCheck_Analyzer(o).IsValid(),id
   l=st.AddShape(o,False);labels[k]=l
   N.Set_s(l,S('GA06-'+id))
   rgb=tuple((int(m['c'][i:i+2],16)/255.)**2.2 for i in (0,2,4))
   ct.SetColor(l,Quantity_Color(*rgb,Quantity_TOC_RGB),XCAFDoc_ColorType.XCAFDoc_ColorGen)
  tr=gp_Trsf();tr.SetTranslation(gp_Vec(*(m['p'] if not single else [0,0,0])))
  comp=st.AddComponent(root,labels[k],TopLoc_Location(tr));nums[id]+=1;N.Set_s(comp,S(m['g']+'-'+id+'-'+str(nums[id]).zfill(2)))
 st.UpdateAssemblies();wr=STEPCAFControl_Writer();wr.SetColorMode(True);wr.SetNameMode(True)
 assert wr.Transfer(doc,STEPControl_AsIs)
 assert wr.Write(str(OUT/(name+'.step')))==IFSelect_RetDone
 print(name,len(objs),len(labels),flush=True)
if __name__=='__main__':
 write([m for m in G if m['id']=='BX1'],'BX1-Carton',True)
 write(G,'GA06-Assembly')
 write([m for m in G if m['g'] in ['Z','V','B','C','K']],'GA06-Lift')
 (Path('model.json')).write_text(json.dumps(dict(parts=parts,items=G),ensure_ascii=False),encoding='utf8')

