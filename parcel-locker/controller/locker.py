"""Controller contract shared between the devboard and host tests."""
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
    return tag, 'INVALID', '-'


class Controller:
    def __init__(self, io):
        self.io = io
        self.seen = []
        self.stopped = False

    def handle(self, line):
        fields = decode(line)
        if not fields:
            return None
        tag, op, arg = fields
        for key, request, answer in self.seen:
            if key == tag:
                if request != line:
                    return [tag, 'ERR', 'ID_CONFLICT', {}]
                return answer
        try:
            state, payload = self.run(op, arg)
        except Exception:
            self.stopped = True
            self.io.off()
            state, payload = 'IO_FAULT', {}
        status = 'OK' if state in ('PONG','STATUS','SLOT','WEIGHT','STOPPED','PIN_TEST','PREFLIGHT') else 'ERR'
        answer = [tag, status, state, payload]
        if len(self.seen) >= 8:
            self.seen.pop(0)
        self.seen.append((tag, line, answer))
        return answer

    def run(self, op, arg):
        if op == 'PING':
            return 'PONG', {'mode':'bench', 'board':'F411CE'}
        if op == 'INVALID':
            return 'BAD_COMMAND', {}
        if op == 'STOP':
            self.stopped = True
            self.io.off()
            return 'STOPPED', {}
        if op == 'STATUS':
            bits, feet = self.io.inputs()
            return 'STATUS', {'bits': bits, 'feet': feet, 'stopped': self.stopped,
                              'mode': 'bench', 'max_g': MAX_G, 'hx_raw': self.io.raw()}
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

