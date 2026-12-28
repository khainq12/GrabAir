"""Check finished side apertures in each exported STEP, including assemblies."""
from pathlib import Path
from OCP.BRepClass3d import BRepClass3d_SolidClassifier
from OCP.BRepBndLib import BRepBndLib
from OCP.Bnd import Bnd_Box
from OCP.TopExp import TopExp_Explorer
from OCP.TopAbs import TopAbs_SOLID,TopAbs_IN,TopAbs_OUT
from OCP.STEPControl import STEPControl_Reader
from OCP.IFSelect import IFSelect_RetDone
from OCP.gp import gp_Pnt

def verify(root):
    for name in ['BOX/CAD/BOX.step','cad/GA06-Lift.step','cad/GA06-Assembly.step']:
        reader=STEPControl_Reader()
        assert reader.ReadFile(str(root/name))==IFSelect_RetDone and reader.TransferRoots()
        solids=TopExp_Explorer(reader.OneShape(),TopAbs_SOLID)
        matches=0
        while solids.More():
            obj=solids.Current()
            solids.Next()
            bounds=Bnd_Box()
            BRepBndLib.AddOptimal_s(obj,bounds,False,False)
            x0,y0,z0,x1,y1,z1=bounds.Get()
            if any(abs(d-e)>.001 for d,e in zip((x1-x0,y1-y0,z1-z0),(300,250,200))):
                continue
            matches+=1
            classifier=BRepClass3d_SolidClassifier(obj)
            for x in (106.9,193.1):
                for y in (109.,115.,124.):
                    classifier.Perform(gp_Pnt(x0+x,y0+y,z0+4.5),1e-6)
                    assert classifier.State()==TopAbs_IN,(name,x,y,'flap')
            for x in (.1,1.5,2.9,297.1,298.5,299.9):
                for dy,dz in [(0,0),(22.95,0),(23.05,0),(0,6.95),(0,7.05),(22.1,6.1),(22.2,6.2),(0,12),(37,0)]:
                    hole=max(0,dy-20)**2+max(0,dz-4)**2<9
                    for sy,sz in [(1,1),(-1,1),(1,-1),(-1,-1)]:
                        classifier.Perform(gp_Pnt(x0+x,y0+125+sy*dy,z0+145+sz*dz),1e-6)
                        assert classifier.State()==(TopAbs_OUT if hole else TopAbs_IN),(name,x,dy,dz)
        assert matches==1,(name,matches)
        print(name,'2 slots, 46 x 14, R3, Y=125 Z=145, through 3 mm walls: OK')

if __name__=='__main__':
    verify(Path(__file__).resolve().parents[1])

