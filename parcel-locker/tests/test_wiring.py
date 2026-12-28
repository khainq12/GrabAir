"""Cross-check the published headers, field leads and MicroPython assignments."""
import csv
import runpy
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]


def rows(file):
    with (ROOT/'docs'/file).open(encoding='utf-8-sig',newline='') as f:
        return list(csv.DictReader(f))


class WiringTest(unittest.TestCase):
    def test_headers(self):
        src=runpy.run_path(str(ROOT/'src/wiring.py'))
        hw=runpy.run_path(str(ROOT/'controller/pins.py'))
        self.assertEqual(src['make_header'](),(ROOT/'controller/pins.py').read_text('utf8'))
        pinout=rows('F411-Pins.csv')
        self.assertEqual([list(row.values()) for row in pinout],src['pins']())
        self.assertEqual(len({i['Header'] for i in pinout}),44)
        self.assertEqual(len(hw['INPUTS']),42)
        self.assertEqual(hw['MAX_G'],2500)
        wire=rows('GA06-Wiring.csv')
        self.assertEqual(len(wire),len({r['ID'] for r in wire}))
        for name,step,direction,enable in hw['AXES']:
            for signal,pin in zip(('STEP','DIR','EN'),(step,direction,enable)):
                self.assertEqual([r['From'] for r in wire if r['Signal']==name+'_'+signal],['E05.P'+pin])
        for i,label in enumerate(hw['INPUTS']):
            srcs=[r for r in wire if r['Signal']==label]
            self.assertEqual(len(srcs),1)
            ch=srcs[0]['To']
            self.assertEqual(ch,src['opt'](i if i<41 else 44)+'.IN')
            self.assertEqual([r['To'] for r in wire if r['From']==ch[:-2]+'OUT'],[src['mcp'](i)])
        for i,pin in enumerate(hw['FEET']):
            self.assertEqual([r['To'] for r in wire if r['From']==src['opt'](41+i)+'.OUT'],['E05.P'+pin])
        for i,slot in enumerate(hw['SLOTS']):
            self.assertEqual([r['From'] for r in wire if r['Signal']=='UNLOCK_'+slot],[src['op'](i)])
        self.assertFalse(any(r['To']=='E05.PB2' for r in wire))
        self.assertEqual([r['To'] for r in wire if r['Signal']=='LAN'],['E11.RJ45'])
        self.assertEqual(len([r for r in wire if r['Interface']=='E14']),4)
        contacts=[r for r in wire if r['From'].startswith('L23.')]
        self.assertEqual(len(contacts),12)
        self.assertEqual({r['From'] for r in contacts},
                         {'L23.'+slot+'.'+side for slot in hw['SLOTS'] for side in ('L','R')})
        self.assertTrue(all(r['Status']=='HOLD' and r['To']=='UNASSIGNED' for r in contacts))


if __name__=='__main__':
    unittest.main()
