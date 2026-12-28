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
        self.assertFalse(any(r['To']=='UNASSIGNED' for r in wire))
        self.assertEqual(hw['AUX_ADDR'],0x23)
        self.assertEqual(hw['SEATS'],tuple(zip(hw['SLOTS'],range(6))))
        for i,slot in enumerate(hw['SLOTS']):
            for side,port,k in [('L','A',i),('R','B',6+i)]:
                src='L23.'+slot+'.'+side
                dest='E16.4.CH%02d'%(k+1)
                self.assertEqual([r['To'] for r in wire if r['From']==src+'.NO'],[dest+'.IN'])
                self.assertEqual([r['From'] for r in wire if r['To']==src+'.COM'],['SENSOR_24V'])
                self.assertEqual([r['To'] for r in wire if r['From']==dest+'.OUT'],['0x23.GP'+port+str(i)])
        self.assertEqual(len({r['To'] for r in wire if r['To'].startswith('0x23.GP')}),14)
        gates={r['Signal']:r['From'] for r in wire}
        self.assertEqual((gates['BRAKE_REQ'],gates['WATCHDOG']),('0x23.GPA7','0x23.GPB7'))
        self.assertEqual([r['To'] for r in wire if r['Signal'] in ('MCP4_A0','MCP4_A1','MCP4_A2')],['3V3','3V3','GND_LOGIC'])


if __name__=='__main__':
    unittest.main()
