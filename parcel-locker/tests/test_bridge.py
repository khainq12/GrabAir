"""No GPIO, motor power, serial port or network required."""
import sys
import json
import tempfile
import time
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT/'controller'), str(ROOT/'edge')]
import bridge
import locker
import pins


class IO:
    def __init__(self):
        self.on = set(pins.INPUTS[6:18]) | {'Z_MIDDLE','X1_CENTER','X2_CENTER',
            'CX_L_HOME','CX_R_HOME','CY_FRONT_HOME','CY_REAR_HOME','HATCH_L_SHUT','HATCH_R_SHUT','SKID_RR'}
        self.feet = '1111'
        self.stops = 0
        self.trays = {slot: (True, True) for slot in pins.SLOTS}

    def tray_contacts(self, slot):
        return self.trays.get(slot)

    def inputs(self):
        return ''.join('1' if name in self.on else '0' for name in pins.INPUTS), self.feet

    def raw(self):
        return 100

    def off(self):
        self.stops += 1

    def weight(self):
        return 'WEIGHT', {'parcel_mass_g': 1250}


class Port:
    def __init__(self):
        self.board = locker.Controller(IO())
        self.frames = []

    def reset_input_buffer(self):
        self.data = []

    def write(self, msg):
        self.frames.append(msg)
        result = self.board.handle(msg.decode().strip())
        self.data = [b'junk\n', b'["deadbeef12341234","OK","IGNORED",{}]\n',
                     json.dumps(result).encode()+b'\n']
        return len(msg)

    def read_until(self, delimiter, limit):
        return self.data.pop(0)


def make_bridge(db=':memory:'):
    link = bridge.CDC('mock')
    link.dev = Port()
    return bridge.Bridge('GA06', db, link)


def request(n, kind, **extra):
    now = int(time.time())
    return dict(station_id='GA06',event_id='%016x'%n,type=kind,
                issued_at=now,expires_at=now+20,**extra)


class BridgeTest(unittest.TestCase):
    def setUp(self):
        self.b = make_bridge()
        self.addCleanup(self.b.db.close)
        self.p = self.b.device.dev
        self.io = self.p.board.io

    def test_cdc(self):
        self.assertEqual(self.b.process(request(1,'ping'))['code'],'PONG')
        reply = self.b.process(request(2,'status'))
        self.assertEqual(self.p.frames[-1],b'GA1 0000000000000002 STATUS -\n')
        self.assertEqual(len(reply['data']['bits']),42)
        self.assertEqual(self.b.process(request(3,'weigh'))['data']['parcel_mass_g'],1250)
        for i,s in enumerate(pins.SLOTS):
            self.assertEqual(self.b.process(request(4+i,'slot_status',slot_id=s))['data'],
                             {'BOX':False,'CLOSED':True,'LOCKED':True,'L23':[True,True]})

    def test_preflight_only(self):
        opts = dict(slot_id='A1',order_id='O1',drone_id='D1',transfer_id='T1')
        for i,name in enumerate(('reserve_inbound','prepare_receive','pickup_authorized','prepare_dispatch')):
            if i==2:
                self.io.on.add('A1_BOX')
            reply = self.b.process(request(1+i,name,**opts))
            self.assertEqual(reply['status'],'PREFLIGHT_ONLY')
            self.assertFalse(reply['executed'])
        self.assertEqual(self.b.process(request(5,'reserve_inbound',**opts))['code'],'SLOT_MISMATCH')
        self.io.feet='1011'
        self.assertEqual(self.b.process(request(6,'center'))['code'],'SKIDS_MISSING')
        self.io.on.remove('A2_LOCKED')
        self.assertEqual(self.b.process(request(7,'center'))['code'],'DOOR_UNSECURED')

    def test_missing_tray_or_fork_away(self):
        i = 0
        opts = dict(order_id='O1', drone_id='D1', transfer_id='T1')
        for slot in pins.SLOTS:
            for kind in ('reserve_inbound', 'prepare_receive', 'pickup_authorized', 'prepare_dispatch'):
                if kind in ('pickup_authorized', 'prepare_dispatch'):
                    self.io.on.add(slot+'_BOX')
                for bad in (None, (True,), (True, False), (False, True), (False, False), (1, 1)):
                    self.io.trays[slot] = bad
                    i += 1
                    reply = self.b.process(request(i, kind, slot_id=slot, **opts))
                    self.assertEqual(reply['code'], 'TRAY_UNVERIFIED')
                    self.assertFalse(reply['executed'])
                self.io.trays[slot] = (True, True)
                for axis in ('X1_CENTER', 'X2_CENTER'):
                    self.io.on.remove(axis)
                    i += 1
                    reply = self.b.process(request(i, kind, slot_id=slot, **opts))
                    self.assertEqual(reply['code'], 'FORK_NOT_HOME')
                    self.assertFalse(reply['executed'])
                    self.io.on.add(axis)

    def test_interlocks(self):
        self.assertEqual(self.b.process(request(1,'check_deck'))['status'],'PREFLIGHT_ONLY')
        self.io.on.add('Z_ROOF')
        self.assertEqual(self.b.process(request(2,'check_deck'))['code'],'DECK_BLOCKED')
        self.assertEqual(self.b.process(request(3,'center'))['code'],'CONFLICTING_INPUTS')
        self.assertEqual(self.b.process(request(4,'stop'))['code'],'STOPPED')
        self.assertEqual(self.io.stops,1)
        self.assertEqual(self.b.process(request(5,'center'))['code'],'STOP_LATCHED')
        self.assertTrue(self.b.process(request(6,'status'))['data']['stopped'])

    def test_replay_after_restart(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)/'db'
            job = request(1,'status')
            first = make_bridge(path)
            saved = first.process(job)
            first.db.close()
            second = make_bridge(path)
            try:
                self.assertEqual(second.process(job),saved)
                self.assertFalse(second.device.dev.frames)
                with self.assertRaisesRegex(ValueError,'id_conflict'):
                    second.process(dict(job,type='stop'))
            finally:
                second.db.close()

    def test_invalid(self):
        job=request(1,'status')
        for update in [dict(type='LOCK_TEST'),dict(type='STEP_TEST'),dict(type='slot_status',slot_id='A4'),
                       dict(type='prepare_receive',slot_id='A1',order_id='O1'),dict(expires_at=0),
                       dict(expires_at=job['issued_at']+31),dict(event_id='BAD'),dict(station_id='GA07'),
                       dict(type='reserve_inbound',slot_id='B1'),dict(gpio='PA1')]:
            with self.assertRaises(ValueError):
                self.b.process(dict(job,**update))
        self.assertFalse(self.p.frames)

    def test_wrong_reply_with_valid_id(self):
        for i, (kind, code, data) in enumerate([
            ('stop', 'PONG', {}), ('weigh', 'STATUS', {}),
            ('status', 'PREFLIGHT', {}), ('center', 'PREFLIGHT', {}),
            ('center', 'PREFLIGHT', {'requested': 'RECEIVE', 'executed': False}),
            ('center', 'PREFLIGHT', {'requested': 'CENTER', 'executed': True}),
        ]):
            job = request(30+i, kind)
            with patch.object(self.b.device, 'send', return_value=[job['event_id'], 'OK', code, data]) as send:
                reply = self.b.process(job)
                self.assertEqual((reply['status'], reply['code'], reply['executed']),
                                 ('ERR', 'UNEXPECTED_REPLY', False))
                self.assertEqual(self.b.process(job), reply)
                send.assert_called_once()

    def test_unconfirmed(self):
        job=request(1,'stop')
        with patch.object(self.b.device,'send',side_effect=TimeoutError) as send:
            self.assertEqual(self.b.process(job)['code'],'USB_UNCONFIRMED')
            self.assertFalse(self.b.process(job)['executed'])
            self.assertEqual(send.call_count,1)

    def test_bad_frame(self):
        for line in ['','xxx','GA1 1234 STOP -','GA1 0000000000000000 STATUS -'+'X'*80]:
            self.assertIsNone(self.p.board.handle(line))
        self.assertEqual(self.p.board.handle('GA1 0000000000000001 STATUS A1')[2],'BAD_COMMAND')
        self.assertEqual(self.p.board.handle('GA1 0000000000000001 STOP -')[2],'ID_CONFLICT')

    def test_limit_over_usb(self):
        with patch.dict(sys.modules,{'machine': SimpleNamespace(Pin=None,SoftI2C=None)}):
            import hardware as hw
        scale = hw.Hardware.__new__(hw.Hardware)
        self.io.weight = scale.weight
        timer = SimpleNamespace(ticks_ms=lambda:0, ticks_diff=lambda a,b:0, sleep_ms=lambda n:None)
        with patch.object(hw,'time',timer), patch.multiple(hw.config,ZERO_COUNTS=100,COUNTS_PER_G=10,STABILITY_G=3):
            for tag,(raw,code,grams) in enumerate([
                (25099,'WEIGHT',2500), (25100,'WEIGHT',2500),
                (25105,'WEIGHT',2500), (25149,'WEIGHT',2500),
                (25150,'OVERWEIGHT',2510), (32100,'OVERWEIGHT',3200)
            ],1):
                scale.raw = lambda: raw
                result = self.b.process(request(tag,'weigh'))
                self.assertEqual(result['code'],code)
                self.assertEqual(result['data']['parcel_mass_g'],(raw-100)/10)
                self.assertEqual(result['data']['intake_mass_g'],grams)
                self.assertEqual(result['executed'],code=='WEIGHT')

    def test_scale_and_input_polarity(self):
        with patch.dict(sys.modules,{'machine': SimpleNamespace(Pin=None,SoftI2C=None)}):
            import hardware as hw
        h = hw.Hardware.__new__(hw.Hardware)
        self.assertEqual(h.weight()[0],'UNCALIBRATED')
        self.assertEqual(h.pin_test('LOCK_TEST','A1')[0],'TEST_DISABLED')
        timer=SimpleNamespace(ticks_ms=lambda:0,ticks_diff=lambda a,b:a-b,sleep_ms=lambda n:None)
        with patch.object(hw,'time',timer),patch.multiple(hw.config,ZERO_COUNTS=100,COUNTS_PER_G=2,STABILITY_G=3):
            for raw,expect in [(5100,'WEIGHT'),(5101,'WEIGHT'),(5110,'OVERWEIGHT'),(90,'CHECK_ZERO')]:
                h.raw=lambda:raw
                self.assertEqual(h.weight()[0],expect)
            h.raw=iter([102,104,104,118,106]).__next__
            self.assertEqual(h.weight()[0],'UNSTABLE')
        h.banks=(32,33,34)
        h.bus=SimpleNamespace(readfrom_mem=lambda a,r,n:
            b'\x7f\x7f' if r==0 else b'\x7f\x3f' if a==34 else b'\x7f\x7f')
        h.feet=[lambda:0,lambda:1,lambda:0]
        h.feet=[SimpleNamespace(value=f) for f in h.feet]
        self.assertEqual(h.inputs(),('0'*41+'1','1011'))


if __name__=='__main__':
    unittest.main()
