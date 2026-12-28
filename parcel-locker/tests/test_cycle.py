"""Fixture in abstract counts only. No hardware profile is supplied."""
import unittest
from unittest.mock import patch
from types import SimpleNamespace
import sys
from test_bridge import make_bridge, request, pins, locker
import cycle
import config

PROFILE = dict(commissioned=True, z_enable=1,
    dir={axis:1 for axis in cycle.AXIS},
    period_ms={axis:2 for axis in cycle.AXIS},
    steps=dict(Z_BOTTOM_SHELF=10,Z_MIDDLE=30,Z_TOP_SHELF=50,Z_ROOF=70,
               X1=6,X2=6,D=6,CX=6,CY=6),
    margin=1,lift=4,enable_ms=10,release_ms=20,pulse_ms=100,settle_ms=60)


class Rig:
    def __init__(self,slot,op,grams):
        self.pos=dict(Z=30,X1=0,X2=0,D=0,CX=0,CY=0)
        self.pulses=[]
        self.slot=slot
        self.side=-1 if slot.startswith('A') else 1
        self.mark=PROFILE['steps'][cycle.LEVELS[int(slot[1])-1]]
        self.permit=True
        self.held=True
        self.feet='0000' if op=='AUTO_PICK' else '1111'
        self.box=op in ('AUTO_SEND','AUTO_PICK')
        self.carry=False
        self.door=0
        self.coil=False
        self.grams=grams
        self.seat_fault=None
        self.bad={}
        self.stuck=False
        self.halt=False
        self.events=[]
        self.pick_count=0

    def snapshot(self):
        z=self.pos['Z']
        v={key:False for key in pins.INPUTS}
        for k in cycle.LEVELS:
            v[k]=z==PROFILE['steps'][k]
        for axis,(home,end) in cycle.LIMITS.items():
            for key in home:
                v[key]=self.pos[axis]==0
            for key in end:
                v[key]=self.pos[axis]==6
        for axis in ('X1','X2'):
            for key,pos in zip(cycle.SIDES,(-6,0,6)):
                v[axis+'_'+key]=self.pos[axis]==pos
        for key in cycle.ALL_DOORS:
            v[key]=True
        if self.door:
            self.door-=1
            v[self.slot+'_CLOSED']=v[self.slot+'_LOCKED']=False
            if not self.door:
                self.box=not self.box
        v[self.slot+'_BOX']=self.box and not self.carry
        v['TRAY_BOX']=self.carry and self.box
        v.update(self.bad)
        seats={k:(True,True) for k in pins.SLOTS}
        seats[self.slot]=self.seat_fault or (not self.carry,not self.carry)
        return v,self.feet,seats,self.permit,self.held

    def pulse(self,axis):
        assert not self.door and not self.coil and self.permit
        assert self.held==(axis!='Z')
        self.pulses.append((axis,self.sign))
        if self.stuck:
            return
        self.pos[axis]+=self.sign
        if axis=='Z':
            if self.pos['X2']==self.side*6 and self.pos['X1']==self.side*6:
                if self.pos['Z']==self.mark+4:
                    self.carry=True
                if self.pos['Z']==self.mark:
                    self.carry=False
            if self.pos['Z']>54:
                assert self.pos['D']==6 and self.pos['CX']==self.pos['CY']==6
        if axis=='D':
            assert self.pos['X1']==self.pos['X2']==0 and self.pos['Z']==self.mark+4

    def enable(self,axis,direction):
        self.sign=1 if direction else -1

    def heartbeat(self):
        self.events.append('tick')

    def brake(self,release):
        self.held=not release

    def hold_z(self):
        assert self.held

    def unlock(self,slot,on):
        assert slot==self.slot
        if on:
            assert self.held and not self.carry and self.pos['X1']==self.pos['X2']==0
            self.door=17
            self.pick_count+=1
        self.coil=on

    def raw(self):
        return self.grams

    def evaluate(self,samples):
        assert len(samples)==5
        return ('OVERWEIGHT' if self.grams>=2505 else 'WEIGHT'),{'parcel_mass_g':self.grams}

    def off(self):
        self.halt=True
        self.coil=False
        self.held=True


class AutoTest(unittest.TestCase):
    def setUp(self):
        mode=patch.multiple(config,AUTO_ENABLED=True,PROFILE=PROFILE,STABILITY_G=1,
                            ZERO_COUNTS=0,COUNTS_PER_G=1)
        mode.start()
        self.addCleanup(mode.stop)
        self.n=0

    def rpc(self,op,arg):
        self.n+=1
        return self.board.handle('GA1 %016x %s %s'%(self.n,op,arg))

    def start(self,op='AUTO_DROP',slot='B2',mass=2500,run=True):
        self.io=Rig(slot,op,mass)
        self.board=locker.Controller(self.io)
        self.op=op
        self.arg='-' if op=='AUTO_CENTER' else slot
        if run:
            self.go()

    def go(self):
        msg=self.rpc(self.op,self.arg)
        self.tag=msg[0]
        self.assertEqual(msg[2],'CYCLE',msg)
        self.c=self.board.cycle

    def finish(self,until=None,ack=True,link=True):
        for i in range(10000):
            if not self.c.busy or self.c.phase==until:
                return
            if i%35==0 and link:
                self.assertEqual(self.rpc('POLL',self.tag)[2],'CYCLE')
            if ack and self.c.phase=='WAIT_QR' and not self.c.authorized:
                self.assertEqual(self.rpc('DROP_AUTH',self.tag)[2],'CYCLE')
            if ack and self.c.phase=='HANDOFF' and not self.c.transferred:
                self.io.box=not self.io.box
                self.assertEqual(self.rpc('TRANSFER',self.tag)[2],'CYCLE')
            self.board.tick(10)
        self.fail('hung cycle')

    def test_all_slots(self):
        for slot in pins.SLOTS:
            for op in cycle.START:
                with self.subTest(slot=slot,op=op):
                    self.start(op,slot)
                    self.finish()
                    self.assertEqual(self.c.result,'COMPLETE',self.c.status())
                    self.assertEqual(self.io.box,op in ('AUTO_RECV','AUTO_DROP'))
                    self.assertTrue(self.io.halt and self.io.held)
                    self.assertFalse(self.io.carry or self.io.coil)
                    self.assertEqual([self.io.pos[k] for k in cycle.AXIS[1:]],[0]*5)

    def test_reject(self):
        for grams in (2505,3200):
            self.start(mass=grams)
            self.finish()
            self.assertEqual(self.c.result,'OVERWEIGHT_RETURNED')
            self.assertEqual(self.io.pick_count,2)
            self.assertFalse(self.io.box)
            self.assertNotIn('D',[a for a,_ in self.io.pulses])
        self.start('AUTO_SEND',mass=2500.5)
        self.finish()
        self.assertEqual(self.c.result,'FLIGHT_LOAD_LIMIT')
        self.assertNotIn('D',[a for a,_ in self.io.pulses])

    def test_interlocks(self):
        for fault,want in [('permit','PERMIT_LOST'),('door','DOOR_UNSECURED'),('tray','TRAY_UNVERIFIED'),
                           ('wire','IO_FAULT'),('sensor','CONFLICTING_INPUTS'),('stall','TRAVEL_LIMIT'),
                           ('brake','BRAKE_NOT_RELEASED'),('feet','SKID_STATE')]:
            self.start('AUTO_SEND')
            self.finish('X1_RIGHT')
            if fault=='permit': self.io.permit=False
            if fault=='door': self.io.bad['A2_LOCKED']=False
            if fault=='tray': self.io.seat_fault=(True,False)
            if fault=='wire': self.io.snapshot=lambda:1/0
            if fault=='sensor': self.io.bad['X1_LEFT']=True
            if fault=='stall': self.io.stuck=True
            if fault=='brake': self.io.brake=lambda _:None
            if fault=='feet': self.io.feet='0111'
            self.finish()
            self.assertEqual(self.c.result,want)
            self.assertTrue(self.io.halt and self.board.stopped)
            self.assertEqual(self.rpc('AUTO_PICK','A1')[2],'STOP_LATCHED')

    def test_loss_and_stop(self):
        for case in ('USB_LOST','STOPPED','LINK_TIMEOUT','SCAN_LATE','TRANSFER_TIMEOUT'):
            self.start('AUTO_SEND')
            self.finish('HANDOFF')
            self.assertTrue(self.c.busy)
            if case=='USB_LOST': self.board.disconnect()
            if case=='STOPPED': self.rpc('STOP','-')
            if case=='SCAN_LATE': self.board.tick(300)
            self.finish(ack=False,link=case!='LINK_TIMEOUT')
            self.assertEqual(self.c.result,case)
            self.assertTrue(self.io.halt and self.board.stopped)

    def test_reseat_required_before_retraction(self):
        for contacts in ((False,True),(True,False),(False,False)):
            self.start('AUTO_SHIP',mass=3200)
            self.finish('WEIGH')
            while self.io.carry and self.c.busy:
                self.board.tick(10)
            self.io.seat_fault=contacts
            self.finish()
            self.assertEqual(self.c.result,'TRAY_UNVERIFIED')
            self.assertEqual(self.io.pos['X2'],6)
            self.assertEqual(self.io.pick_count,1)

    def test_token_and_latch(self):
        self.start('AUTO_SEND')
        self.assertEqual(self.rpc('TRANSFER',self.tag)[2],'NOT_WAITING')
        self.assertEqual(self.rpc('POLL','f'*16)[2],'NO_SUCH_CYCLE')
        self.assertEqual(self.rpc('AUTO_DROP','B2')[2],'BUSY')
        self.finish('HANDOFF')
        self.rpc('TRANSFER',self.tag)
        self.finish()
        self.assertEqual(self.c.result,'LOAD_CHANGED')

    def test_default_and_bad_profile(self):
        self.start(run=False)
        with patch.object(config,'AUTO_ENABLED',False):
            self.assertEqual(self.rpc('AUTO_DROP','B2')[2],'AUTO_DISABLED')
        with patch.object(config,'PROFILE',None):
            self.assertEqual(self.rpc('AUTO_DROP','B2')[2],'NO_PROFILE')
        self.assertFalse(self.io.pulses)

    def test_all_l23_pairs(self):
        with patch.dict(sys.modules,{'machine':SimpleNamespace(Pin=None,SoftI2C=None)}):
            import hardware
        h=hardware.Hardware.__new__(hardware.Hardware)
        h.aux=bytearray(2)
        def read(addr,reg,n):
            self.assertEqual((addr,n),(0x23,2))
            return {0:b'\x7f\x7f',0x14:bytes(h.aux),0x12:sample}[reg]
        h.bus=SimpleNamespace(readfrom_mem=read)
        for i,slot in enumerate(pins.SLOTS):
            for a,b in [(0,0),(0,1),(1,0),(1,1)]:
                sample=bytes((255^(a<<i),255^(b<<i)))
                self.assertEqual(h.tray_contacts(slot),(bool(a),bool(b)))
                self.assertEqual(h.tray_contacts(pins.SLOTS[(i+1)%6]),(False,False))


    def test_order_drone_then_drop(self):
        self.start('AUTO_SHIP',run=False)
        self.io.feet='0000'
        self.go()
        self.assertEqual(self.c.result,'SKID_STATE')
        self.assertFalse(self.io.pick_count)
        self.start('AUTO_SHIP')
        self.finish('WAIT_QR',ack=False)
        self.assertEqual((self.io.pos['CX'],self.io.pos['CY']),(6,6))
        self.assertFalse(self.io.pick_count)
        self.assertEqual(self.rpc('TRANSFER',self.tag)[2],'NOT_WAITING')
        self.finish(ack=False)
        self.assertEqual(self.c.result,'QR_TIMEOUT')
        self.assertFalse(self.io.pick_count)
        self.start('AUTO_SHIP',mass=3200)
        self.finish()
        self.assertEqual(self.c.result,'OVERWEIGHT_RETURNED')
        self.assertEqual(self.io.pick_count,2)
        self.assertFalse(self.io.box or self.io.carry or any(a=='D' for a,_ in self.io.pulses))

    def test_pi_auto(self):
        b=make_bridge()
        board=b.device.dev.board
        io=board.io=Rig('B2','AUTO_SHIP',2190)
        context=dict(order_id='shop3',transfer_id='leg1',drone_id='D1',slot_id='B2')
        job=request(100,'auto_ship',**context)
        reply=b.process(job)
        self.assertEqual(reply['status'],'RUNNING')
        self.assertFalse(reply['executed'])
        context.update(cycle_id=job['event_id'])
        with self.assertRaises(ValueError):
            b.process(request(101,'transfer_confirmed',**context))
        seen=[]
        for _ in range(1000):
            for j in range(25):
                board.tick(10)
            reply=b.poll()
            if not b.active:
                break
            phase=reply['code']
            if phase in ('WAIT_QR','HANDOFF') and phase not in seen:
                seen.append(phase)
                cmd='drop_confirmed' if phase=='WAIT_QR' else 'transfer_confirmed'
                with self.assertRaises(ValueError):
                    b.process(request(104,cmd,**dict(context,drone_id='D2')))
                ok=b.process(request(110+len(seen),cmd,**context))
                self.assertEqual(ok['code'],'CONFIRMED')
                if phase=='HANDOFF':
                    io.box=False
        self.assertEqual(seen,['WAIT_QR','HANDOFF'])
        self.assertTrue(reply['executed'],reply)
        self.assertEqual(b.process(job),reply)
        self.assertEqual(io.pick_count,1)
        self.assertEqual(board.handle('GA1 '+job['event_id']+' AUTO_SHIP B2')[3]['phase'],'DONE')
