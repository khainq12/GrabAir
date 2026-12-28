"""Controller contract shared between the devboard and host tests."""
import config
from cycle import Cycle, START, Fault
from pins import MAX_G, AXES, SLOTS, INPUTS

SIMPLE = ('PING', 'STATUS', 'WEIGH', 'STOP', 'CENTER', 'CLEAR')
SLOT_COMMANDS = ('RESERVE', 'PICKUP', 'DISPATCH', 'RECEIVE', 'SLOT')
TESTS = ('STEP_TEST', 'LOCK_TEST')


def decode(line):
    if len(line) > 96:
        return None
    fields = line.split()
    if len(fields) != 4 or fields[0] != 'GA1':
        return None
    _, tag, op, arg = fields
    if len(tag) != 16 or any(c not in '0123456789abcdef' for c in tag):
        return None
    if op in SIMPLE and arg == '-' or op in SLOT_COMMANDS + ('LOCK_TEST',) and arg in SLOTS:
        return tag, op, arg
    if op == 'STEP_TEST' and any(arg == a[0] for a in AXES):
        return tag, op, arg
    if (op in START and ((op=='AUTO_CENTER' and arg=='-') or
                         (op!='AUTO_CENTER' and arg in SLOTS))):
        return tag, op, arg
    if op in ('POLL','TRANSFER','DROP_AUTH') and len(arg)==16 and all(c in '0123456789abcdef' for c in arg):
        return tag,op,arg
    return tag, 'INVALID', '-'


class Controller:
    def __init__(self, io):
        self.io = io
        self.seen = []
        self.stopped = False
        self.cycle = None

    def tick(self,delta):
        if self.cycle and self.cycle.busy:
            self.cycle.tick(delta)
            if not self.cycle.busy and self.cycle.phase!='DONE':
                self.stopped=True

    def trip(self,reason):
        self.stopped=True
        if self.cycle and self.cycle.busy:
            self.cycle.fail(reason)
        else:
            self.io.off()

    def disconnect(self):
        if self.cycle and self.cycle.busy:
            self.trip('USB_LOST')
        else:
            self.io.off()


    def handle(self, line):
        fields = decode(line)
        if not fields:
            return None
        tag, op, arg = fields
        c=self.cycle
        if c and tag==c.tag:
            if (op,arg)!=(c.op,c.slot):
                return [tag,'ERR','ID_CONFLICT',{}]
            return [tag,'OK','CYCLE',c.status()]
        for key, request, answer in self.seen:
            if key == tag:
                if request != line:
                    return [tag, 'ERR', 'ID_CONFLICT', {}]
                return answer
        try:
            state, payload = self.run(op, arg, tag)
        except Exception:
            self.trip('IO_FAULT')
            state, payload = 'IO_FAULT', {}
        status = 'OK' if state in ('PONG','STATUS','SLOT','WEIGHT','STOPPED','PIN_TEST','PREFLIGHT','CYCLE') else 'ERR'
        answer = [tag, status, state, payload]
        if len(self.seen) >= 8:
            self.seen.pop(0)
        self.seen.append((tag, line, answer))
        return answer

    def run(self, op, arg, tag=None):
        if op == 'PING':
            return 'PONG', {'mode':'auto' if config.AUTO_ENABLED else 'bench', 'board':'F411CE'}
        if op == 'INVALID':
            return 'BAD_COMMAND', {}
        if op == 'STOP':
            self.trip('STOPPED')
            return 'STOPPED', {}
        if op in ('POLL','TRANSFER','DROP_AUTH'):
            c=self.cycle
            if not c or c.tag!=arg:
                return 'NO_SUCH_CYCLE', {}
            if op=='DROP_AUTH':
                if not c.busy or c.phase!='WAIT_QR' or c.authorized:
                    return 'NOT_WAITING', {}
                c.authorized=True
            if op=='TRANSFER':
                if not c.busy or c.phase!='HANDOFF' or c.transferred:
                    return 'NOT_WAITING', {}
                c.transferred=True
            c.lease=0
            return 'CYCLE', c.status()
        if self.cycle and self.cycle.busy:
            if op=='STATUS':
                return 'STATUS',self.cycle.status()
            return 'BUSY', {}
        if op in START:
            if self.stopped:
                return 'STOP_LATCHED', {}
            if not config.AUTO_ENABLED:
                return 'AUTO_DISABLED', {}
            if config.ALLOW_PIN_TEST:
                return 'TEST_MODE', {}
            if op in ('AUTO_DROP','AUTO_SHIP','AUTO_SEND','AUTO_RECV') and (config.ZERO_COUNTS is None or
                    not config.COUNTS_PER_G or not config.STABILITY_G or config.STABILITY_G<=0):
                return 'UNCALIBRATED', {}
            try:
                self.cycle=Cycle(self.io,config.PROFILE,tag,op,arg)
            except Fault as exc:
                return str(exc), {}
            self.tick(0)
            return 'CYCLE',self.cycle.status()
        if op == 'STATUS':
            bits, feet = self.io.inputs()
            return 'STATUS', {'bits': bits, 'feet': feet, 'stopped': self.stopped,
                              'mode': 'auto' if config.AUTO_ENABLED else 'bench', 'max_g': MAX_G, 'hx_raw': self.io.raw()}
        if op == 'WEIGH':
            return self.io.weight()
        if self.stopped:
            return 'STOP_LATCHED', {}
        if op in TESTS:
            return self.io.pin_test(op, arg)
        bits, feet = self.io.inputs()
        if len(bits) != len(INPUTS):
            return 'IO_FAULT', {}
        v = {name: state == '1' for name, state in zip(INPUTS, bits)}
        if op in SLOT_COMMANDS:
            slot = {key: v[arg+'_'+key] for key in ('BOX', 'CLOSED', 'LOCKED')}
            if op == 'SLOT':
                contacts=self.io.tray_contacts(arg)
                if contacts is not None:
                    slot['L23']=contacts
                return 'SLOT', slot
            if not slot['CLOSED'] or not slot['LOCKED']:
                return 'DOOR_UNSECURED', slot
            if slot['BOX'] != (op in ('DISPATCH', 'PICKUP')):
                return 'SLOT_MISMATCH', slot
        if not all(v[s+'_CLOSED'] and v[s+'_LOCKED'] for s in SLOTS):
            return 'DOOR_UNSECURED', {}
        if op in ('CENTER', 'RECEIVE', 'DISPATCH') and feet != '1111':
            return 'SKIDS_MISSING', {}
        if op == 'CLEAR':
            if (not v['X1_CENTER'] or not v['X2_CENTER'] or v['Z_ROOF']
                    or sum(v[s] for s in ('Z_TOP_SHELF','Z_MIDDLE','Z_BOTTOM_SHELF')) != 1):
                return 'DECK_BLOCKED', {}
            for name in ('CX_L', 'CX_R', 'CY_FRONT', 'CY_REAR'):
                if not v[name+'_HOME'] or v[name+'_IN']:
                    return 'DECK_BLOCKED', {}
            for name in ('HATCH_L', 'HATCH_R'):
                if not v[name+'_SHUT'] or v[name+'_OPEN']:
                    return 'DECK_BLOCKED', {}
        for prefix in ('X1_', 'X2_'):
            if sum(v[prefix+s] for s in ('LEFT','CENTER','RIGHT')) > 1:
                return 'CONFLICTING_INPUTS', {}
        if sum(v[s] for s in ('Z_TOP_SHELF','Z_MIDDLE','Z_BOTTOM_SHELF','Z_ROOF')) > 1:
            return 'CONFLICTING_INPUTS', {}
        for s in ('L','R'):
            if v['HATCH_'+s+'_SHUT'] and v['HATCH_'+s+'_OPEN']:
                return 'CONFLICTING_INPUTS', {}
        for s in ('CX_L','CX_R','CY_FRONT','CY_REAR'):
            if v[s+'_HOME'] and v[s+'_IN']:
                return 'CONFLICTING_INPUTS', {}
        if op in ('RESERVE', 'PICKUP', 'DISPATCH', 'RECEIVE'):
            if not (v['X1_CENTER'] and v['X2_CENTER']):
                return 'FORK_NOT_HOME', {}
            contacts = self.io.tray_contacts(arg)
            if (not isinstance(contacts, tuple) or len(contacts) != 2
                    or contacts[0] is not True or contacts[1] is not True):
                return 'TRAY_UNVERIFIED', {}
        # A preflight is deliberately distinct from physical completion.
        return 'PREFLIGHT', {'requested': op, 'executed': False}

