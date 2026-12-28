"""Cooperative GA06 sequencer. One input scan and at most one STEP per tick."""
from pins import SLOTS, AXES, MAX_G
import config

START = ('AUTO_SHIP', 'AUTO_DROP', 'AUTO_PICK', 'AUTO_SEND', 'AUTO_RECV', 'AUTO_CENTER')
LEVELS = ('Z_TOP_SHELF', 'Z_MIDDLE', 'Z_BOTTOM_SHELF', 'Z_ROOF')
AXIS = tuple(row[0] for row in AXES)
LIMITS = {
    'D': (('HATCH_L_SHUT','HATCH_R_SHUT'), ('HATCH_L_OPEN','HATCH_R_OPEN')),
    'CX': (('CX_L_HOME','CX_R_HOME'), ('CX_L_IN','CX_R_IN')),
    'CY': (('CY_FRONT_HOME','CY_REAR_HOME'), ('CY_FRONT_IN','CY_REAR_IN'))
}
SIDES = ('LEFT','CENTER','RIGHT')
ENDS = tuple(tuple(a + '_' + s for s in SIDES) for a in ('X1','X2'))
PAIRS = tuple((x,y) for a,b in LIMITS.values() for x,y in zip(a,b))
ALL_DOORS = tuple(s+'_'+k for s in SLOTS for k in ('CLOSED','LOCKED'))

class Fault(Exception):
    pass

def require(ok, code):
    if not ok:
        raise Fault(code)

def check_profile(p):
    require(isinstance(p,dict), 'NO_PROFILE')
    for field in ('dir','steps','period_ms'):
        require(isinstance(p.get(field),dict), 'NO_PROFILE')
    for axis in AXIS:
        require(p['dir'].get(axis) in (0,1), 'BAD_DIRECTION')
        require(type(p['period_ms'].get(axis)) is int and 1 <= p['period_ms'][axis] <= 100, 'BAD_RATE')
    for key in AXIS[1:] + LEVELS + ('lift','margin','enable_ms','release_ms','pulse_ms','settle_ms'):
        n = p['steps'].get(key) if key in AXIS[1:]+LEVELS else p.get(key)
        require(type(n) is int and 0 < n <= 1000000,'BAD_PROFILE')
    z = [p['steps'][key] for key in LEVELS]
    require(z[3]>z[0]>z[1]>z[2] and min(z[3]-z[0],z[0]-z[1],z[1]-z[2])>p['lift']+2*p['margin'],'BAD_Z_MAP')
    require(min(p['steps'][k] for k in AXIS[1:])>2*p['margin'] and p['lift']>2*p['margin'],'BAD_WINDOW')
    require(p['enable_ms']<=1000 and p['release_ms']<=2000 and 1<=p['pulse_ms']<=500 and 20<=p['settle_ms']<=2000,'BAD_TIMING')
    require(p.get('z_enable') in (0,1) and p.get('commissioned') is True,'NOT_COMMISSIONED')

class Cycle:
    def __init__(self,io,profile,tag,op,slot):
        check_profile(profile)
        self.io,self.p,self.tag,self.op,self.slot = io,profile,tag,op,slot
        self.level = LEVELS[int(slot[1])-1] if slot in SLOTS else None
        self.side = 'LEFT' if slot[0]=='A' else 'RIGHT'
        self.at,self.age,self.lease,self.beat = 0,0,0,0
        self.phase,self.result,self.data = 'CHECK','RUNNING',{}
        self.busy,self.transferred,self.access = True,False,False
        self.seated,self.cargo,self.air = True,None,op in ('AUTO_SEND','AUTO_RECV','AUTO_CENTER','AUTO_SHIP')
        self.authorized=False
        self.pose = {'X1':'CENTER','X2':'CENTER','D':0,'CX':0,'CY':0}
        self.moving,self.release,self.zmark = None,False,None
        self.generator = self.sequence()

    def status(self):
        return {'cycle_id':self.tag,'op':self.op,'slot':self.slot,'phase':self.phase,
                'result':self.result,'busy':self.busy,'data':self.data}

    def fail(self,reason):
        self.busy=False
        self.result=reason
        self.io.off()

    def tick(self,delta):
        if not self.busy:
            return
        try:
            require(0<=delta<=config.MAX_TICK_MS,'SCAN_LATE')
            self.at+=delta
            self.lease+=delta
            self.beat+=delta
            require(self.lease<config.LEASE_MS,'LINK_TIMEOUT')
            require(self.at<config.CYCLE_MS,'CYCLE_TIMEOUT')
            self.v,feet,self.seats,ok,held=self.io.snapshot()
            self.held=held
            require(ok,'PERMIT_LOST')
            require(feet==('0000' if self.op=='AUTO_PICK' else '1111'),'SKID_STATE')
            if self.beat>=50:
                self.io.heartbeat()
                self.beat=0
            for s in SLOTS:
                if not self.access or self.slot!=s:
                    require(self.v[s+'_CLOSED'] and self.v[s+'_LOCKED'],'DOOR_UNSECURED')
                if s!=self.slot or self.seated is not None:
                    expected=True if s!=self.slot else self.seated
                    require(self.seats[s]==(expected,expected),'TRAY_UNVERIFIED')
            if self.cargo is not None:
                require(self.v['TRAY_BOX']==self.cargo,'LOAD_CHANGED')
            for group in ENDS+(LEVELS,)+PAIRS:
                require(sum(1 for k in group if self.v[k])<=1,'CONFLICTING_INPUTS')
            for axis,position in self.pose.items():
                if axis!=self.moving:
                    require(self.reached(axis,position),'POSITION_LOST')
            if self.moving!='Z':
                require(self.held,'BRAKE_NOT_HELD')
                if self.zmark:
                    require(self.v[self.zmark],'Z_REFERENCE_LOST')
                elif self.zmark=='':
                    require(not any(self.v[k] for k in LEVELS),'Z_REFERENCE_LOST')
            next(self.generator)
        except StopIteration:
            self.io.off()
            self.busy=False
            self.phase='DONE'
            if self.result=='RUNNING':
                self.result='COMPLETE'
        except Fault as exc:
            self.fail(str(exc))
        except Exception:
            self.fail('IO_FAULT')

    def wait(self,ms):
        until=self.at+ms
        while self.at<until:
            yield

    def reached(self,axis,dest):
        if axis in LIMITS:
            return all(self.v[k] for k in LIMITS[axis][dest])
        return self.v[axis+'_'+dest]

    def drive(self,axis,dest):
        start=self.pose[axis]
        if start==dest:
            return
        if axis.startswith('X'):
            direction=SIDES.index(dest)-SIDES.index(start)
            require(abs(direction)==1,'X_PATH')
        else:
            direction=dest-start
        steps=self.p['steps'][axis]
        self.phase=axis+'_'+str(dest)
        self.io.enable(axis,direction>0)
        yield from self.wait(self.p['enable_ms'])
        self.moving=axis
        count=0
        while not self.reached(axis,dest):
            if axis in LIMITS:
                require(not any(self.v[k] for k in LIMITS[axis][dest]),'PAIR_SKEW')
            else:
                third=SIDES[2] if 'LEFT' in (dest,start) else SIDES[0]
                require(not self.v[axis+'_'+third],'WRONG_END')
            require(count<steps+self.p['margin'],'TRAVEL_LIMIT')
            self.io.pulse(axis)
            count+=1
            yield from self.wait(self.p['period_ms'][axis])
        require(count>=steps-self.p['margin'],'EARLY_LIMIT')
        self.pose[axis]=dest
        self.moving=None
        yield from self.wait(config.DEBOUNCE_MS)

    def zmove(self,target,mark):
        distance=target-self.z
        if not distance:
            require(mark==self.zmark,'Z_MAP')
            return
        self.phase='Z_'+(mark or 'CARRY')
        self.io.enable('Z',distance>0)
        yield from self.wait(self.p['enable_ms'])
        self.moving='Z'
        self.io.brake(True)
        yield from self.wait(self.p['release_ms'])
        require(not self.held,'BRAKE_NOT_RELEASED')
        sign=1 if distance>0 else -1
        for _ in range(abs(distance)):
            require(not self.held,'BRAKE_APPLIED')
            for key in LEVELS:
                if self.v[key]:
                    require(abs(self.z-self.p['steps'][key])<=self.p['margin'],'Z_POSITION')
            self.io.pulse('Z')
            self.z+=sign
            yield from self.wait(self.p['period_ms']['Z'])
        self.io.brake(False)
        until=self.at+config.BRAKE_TIMEOUT_MS
        while not self.held:
            require(self.at<until,'BRAKE_TIMEOUT')
            yield
        self.zmark=mark
        self.moving=None
        yield from self.wait(config.DEBOUNCE_MS)
        self.io.hold_z()

    def fork(self,out):
        for axis in (('X1','X2') if out else ('X2','X1')):
            yield from self.drive(axis,self.side if out else 'CENTER')

    def center(self,engage):
        for axis in (('CX','CY') if engage else ('CY','CX')):
            yield from self.drive(axis,1 if engage else 0)

    def door(self,deposit):
        require(self.op in ('AUTO_DROP','AUTO_SHIP','AUTO_PICK') and self.seated is True and self.held,'ACCESS_DENIED')
        require(self.pose['X1']==self.pose['X2']=='CENTER' and self.pose['D']==0,'ACCESS_DENIED')
        self.phase='OPEN_FOR_DROP' if deposit else 'OPEN_FOR_PICKUP'
        self.access=True
        start=self.at
        self.io.unlock(self.slot,True)
        opened=False
        stable=None
        pulsing=True
        while True:
            yield
            closed=self.v[self.slot+'_CLOSED']
            locked=self.v[self.slot+'_LOCKED']
            require(closed or not locked,'LOCK_CONFLICT')
            if not closed:
                opened=True
            if pulsing and (opened or self.at-start>=self.p['pulse_ms']):
                self.io.unlock(self.slot,False)
                pulsing=False
            require(self.at-start<config.DOOR_MS,'DOOR_TIMEOUT')
            if opened and closed and locked:
                if stable is None:
                    stable=self.at
                if self.at-stable>=config.DEBOUNCE_MS:
                    require(self.v[self.slot+'_BOX']==deposit,'SLOT_MISMATCH')
                    break
            else:
                stable=None
        self.access=False

    def weigh(self):
        self.phase='WEIGH'
        yield from self.wait(self.p['settle_ms'])
        start=self.at
        samples=[]
        while len(samples)<5:
            require(self.at-start<config.WEIGH_MS,'SCALE_TIMEOUT')
            sample=self.io.raw()
            if sample is not None:
                samples.append(sample)
            yield
        state,self.data=self.io.evaluate(samples)
        require(state in ('WEIGHT','OVERWEIGHT'),state)
        require(self.data['parcel_mass_g']>0,'NO_LOAD')
        return state

    def sequence(self):
        levels=[k for k in LEVELS[:3] if self.v[k]]
        require(len(levels)==1 and not self.v['TRAY_BOX'],'NOT_PARKED')
        self.zmark=levels[0]
        self.z=self.p['steps'][self.zmark]
        yield from self.wait(config.DEBOUNCE_MS)
        if self.op=='AUTO_CENTER':
            yield from self.center(True)
            yield from self.center(False)
            return
        require(self.v[self.slot+'_BOX']==(self.op in ('AUTO_PICK','AUTO_SEND')),'SLOT_MISMATCH')
        if self.op=='AUTO_PICK':
            yield from self.door(False)
            return
        if self.air:
            yield from self.center(True)
        if self.op=='AUTO_SHIP':
            self.phase='WAIT_QR'
            deadline=self.at+config.QR_MS
            while not self.authorized:
                if self.at>=deadline:
                    yield from self.center(False)
                    self.result='QR_TIMEOUT'
                    return
                yield
            require(not self.v[self.slot+'_BOX'],'SLOT_MISMATCH')
        if self.op in ('AUTO_SHIP','AUTO_DROP'):
            yield from self.door(True)
        low=self.p['steps'][self.level]
        high=low+self.p['lift']
        yield from self.zmove(low,self.level)
        yield from self.fork(True)
        self.seated=None
        yield from self.zmove(high,'')
        self.seated=False
        self.cargo=self.op!='AUTO_RECV'
        yield from self.wait(config.DEBOUNCE_MS)
        over=False
        if self.cargo:
            over=(yield from self.weigh())=='OVERWEIGHT'
        blocked=self.op in ('AUTO_SEND','AUTO_SHIP') and self.data['parcel_mass_g']>MAX_G
        if self.air and not (over or blocked):
            yield from self.fork(False)
            yield from self.drive('D',1)
            yield from self.zmove(self.p['steps']['Z_ROOF'],'Z_ROOF')
            self.phase='HANDOFF'
            self.cargo=None
            deadline=self.at+config.HANDOFF_MS
            while not self.transferred:
                require(self.at<deadline,'TRANSFER_TIMEOUT')
                yield
            self.cargo=self.op=='AUTO_RECV'
            yield from self.wait(config.DEBOUNCE_MS)
            if self.cargo:
                require((yield from self.weigh())=='WEIGHT','INBOUND_OVERWEIGHT')
            yield from self.zmove(high,'')
            yield from self.drive('D',0)
            yield from self.fork(True)
        # E35 can drop as the rails take the load. Prove both seats before
        # withdrawing, then use the compartment sensor for the parcel.
        self.seated=None
        self.cargo=None
        yield from self.zmove(low,self.level)
        self.seated=True
        yield from self.wait(config.DEBOUNCE_MS)
        expected=over or blocked or self.op not in ('AUTO_SEND','AUTO_SHIP')
        require(self.v[self.slot+'_BOX']==expected,'SLOT_MISMATCH')
        yield from self.fork(False)
        require(not self.v['TRAY_BOX'],'FORK_NOT_CLEAR')
        require(self.v[self.slot+'_BOX']==expected,'SLOT_MISMATCH')
        if (over or blocked) and self.op in ('AUTO_DROP','AUTO_SHIP'):
            yield from self.door(False)
            self.result='OVERWEIGHT_RETURNED' if over else 'FLIGHT_LIMIT_RETURNED'
        elif over or blocked:
            self.result='OVERWEIGHT' if over else 'FLIGHT_LOAD_LIMIT'
        if self.air:
            yield from self.center(False)
