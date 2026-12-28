from spec import *
from OCP.gp import gp_Pnt
from OCP.BRepBuilderAPI import BRepBuilderAPI_MakeFace,BRepBuilderAPI_MakePolygon
from OCP.BRepAlgoAPI import BRepAlgoAPI_Cut
from OCP.TopAbs import TopAbs_FACE,TopAbs_VERTEX
from OCP.TopExp import TopExp_Explorer
from OCP.BRep import BRep_Tool
from OCP.TopoDS import TopoDS
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
def face(p):
 wire=BRepBuilderAPI_MakePolygon()
 for x,y in p:wire.Add(gp_Pnt(x,y,0))
 wire.Close();return BRepBuilderAPI_MakeFace(wire.Wire()).Face()
def openings(inset=0):
 c=t+inset
 out=face([(c,c),(300-c,c),(300-c,250-c),(c,250-c)])
 for _,p,_ in folded_floor():out=BRepAlgoAPI_Cut(out,face(p)).Shape()
 f=TopExp_Explorer(out,TopAbs_FACE);total=0
 while f.More():
  g=GProp_GProps();BRepGProp.SurfaceProperties_s(f.Current(),g);total+=g.Mass()
  v=TopExp_Explorer(f.Current(),TopAbs_VERTEX);corners=set()
  while v.More():
   q=BRep_Tool.Pnt_s(TopoDS.Vertex_s(v.Current()));corners.add((round(q.X(),2),round(q.Y(),2)));v.Next()
  print(round(g.Mass(),2),sorted(corners))
  f.Next()
 print('inset',inset,'gap area mm2',round(total,3))
 return total
def verify_tuck():
 from math import hypot,sin,cos,radians,isclose
 front,right,rear,left=floor_flaps()
 edge=b-front[4][1]
 notch=front[5][0]-front[4][0]
 width=tab_x[1]-tab_x[0]
 assert len(creases())==14
 assert floor_z==(2*t,t,0,t)
 assert tab_x[0]>max(d for u,d in left) and a-tab_x[1]>max(d for u,d in right)
 assert notch-width==10 and sum(tab_x)==a
 assert all((x,knee) in rear for x in tab_x)
 assert max(d for u,d in rear)==bottom
 reach=hypot(knee,bottom-knee)
 assert reach+t/2<edge
 for i in range(901):
  angle=radians(i/10)
  # Tongue pre-bent by 90 degrees during the swing. Check both ends.
  for l in (0,bottom-knee):
   d=knee*sin(angle)+l*cos(angle)
   z=-knee*cos(angle)+l*sin(angle)
   assert isclose(hypot(d,z),hypot(knee,l))
   assert d+t/2<edge
  # Turn the tip inside only after the rear flap reaches horizontal.
  assert knuckle-knee+(bottom-knuckle)*cos(angle)>=floor_z[0]+t
 overlap=knee+(bottom-knuckle)-edge
 assert overlap==22 and b-2*flap==1
 assert knuckle-knee-floor_z[0]-t==1
 print('Ideal hinge path: notch',notch,'tongue',width,'edge minus sweep',round(edge-reach,2),'overlap',overlap,'mm')

if __name__=='__main__':
 verify_tuck()
 assert openings()<46

