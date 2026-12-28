"""Rà giao khối các mối lắp bên trong thang. Chạy từ src với Python 3.11."""
from OCP.BRepAlgoAPI import BRepAlgoAPI_Common
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps
from OCP.gp import gp_Trsf, gp_Vec
from OCP.TopLoc import TopLoc_Location

from cad import solid
from hardware import screws
from layout import G
from spec import Z, HANDOFF, z0


def locate(item):
    shift = gp_Trsf()
    shift.SetTranslation(gp_Vec(*item['p']))
    return solid(item).Moved(TopLoc_Location(shift))


def verify():
    bolts = screws(G)
    shapes = {}
    def get(m):
        if id(m) not in shapes:
            shapes[id(m)] = locate(m)
        return shapes[id(m)]

    def check(a,b):
        overlap = BRepAlgoAPI_Common(get(a), get(b))
        assert overlap.IsDone()
        props = GProp_GProps()
        BRepGProp.VolumeProperties_s(overlap.Shape(),props)
        assert props.Mass() < 1e-5, (a['id'], a['p'], b['id'], b['p'], props.Mass())

    # The carriage and both ribs move with the Z01 screw heads.
    mounts = [m for m in bolts if m['host']=='Z01']
    assert len(mounts)==16
    for part in G:
        if part['id'] in ('X01','Z15'):
            for bolt in mounts:
                check(bolt,part)
        if part['id']=='X06':
            for bolt in bolts:
                if bolt['host'] in ('X01','X02') and bolt['g']==part['g']:
                    check(bolt,part)
        if part['id']=='Z05':
            assert part['p'][2] + min(Z)-8-z0 >= 40
            assert part['p'][2] + part['d'][2]+HANDOFF-3-z0 <= 1440
    shaft, = [m for m in G if m['id']=='Z07']
    wheel, = [m for m in G if m['id']=='Z13' and m['p'][0]<800]
    check(shaft,wheel)
    print('Z01 / X01 / Z15, X06, Z05 and Z07 / Z13 OK')


if __name__=='__main__':
    verify()
