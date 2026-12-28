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
 for _,p in folded_floor():out=BRepAlgoAPI_Cut(out,face(p)).Shape()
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
if __name__=='__main__':openings(0);openings(5)

