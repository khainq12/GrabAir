"""WeAct MiniF4 V2.0, STM32F411CEU6, 25 MHz, U3 not fitted."""
import machine
import time
from machine import Pin, SoftI2C
from pins import AXES, FEET, MAX_G, SLOTS, SCL, SDA, DOUT, SCK, AUX_ADDR, SEATS, AUX_INPUT, AUX_OUTPUT
import config


class Hardware:
    def __init__(self):
        self.profile = config.PROFILE if config.AUTO_ENABLED else None
        self.z_idle = 1 - self.profile['z_enable'] if self.profile else 0
        self.key = Pin('A0', Pin.IN, Pin.PULL_UP)
        self.axes = {}
        for name, step, direction, enable in AXES:
            # Z chain is disconnected on the bench. No ENA logic is safety rated.
            en = Pin(enable, Pin.OUT, value=self.z_idle if name == 'Z' else 1)
            self.axes[name] = (Pin(step, Pin.OUT, value=0),
                               Pin(direction, Pin.OUT, value=0), en)
        self.feet = [Pin(p, Pin.IN, Pin.PULL_UP) for p in FEET]
        self.clock = Pin(SCK, Pin.OUT, value=0)
        self.data = Pin(DOUT, Pin.IN, Pin.PULL_UP)
        self.bus = SoftI2C(scl=Pin(SCL), sda=Pin(SDA), freq=100000, timeout=12000)
        self.banks = (0x20, 0x21, 0x22)
        self.aux = bytearray(2)
        self.off()
        for addr in self.banks+(AUX_ADDR,):
            self.bus.writeto_mem(addr, 0x14, b'\0\0')       # OLATA/B
            self.bus.writeto_mem(addr, 0x0c, b'\x7f\x7f')  # GPPUA/B
            self.bus.writeto_mem(addr, 0, b'\x7f\x7f')     # IODIRA/B

    def off(self):
        self.aux[:] = b'\x00\x00'
        try:
            self.bus.writeto_mem(AUX_ADDR,0x14,self.aux)
        except OSError:
            pass
        for name, (step, direction, enable) in self.axes.items():
            enable.value(self.z_idle if name == 'Z' else 1)
            step.off()
            direction.off()
        for addr in self.banks:
            try:
                self.bus.writeto_mem(addr, 0x14, b'\0\0')
            except OSError:
                pass

    def _aux_read(self):
        if self.bus.readfrom_mem(AUX_ADDR, 0, 2) != b'\x7f\x7f':
            raise OSError('MCP4 reset')
        if self.bus.readfrom_mem(AUX_ADDR, 0x14, 2) != self.aux:
            raise OSError('MCP4 output mismatch')
        return self.bus.readfrom_mem(AUX_ADDR,0x12,2)

    def tray_contacts(self,slot):
        a,b = self._aux_read()
        mask = 1 << SLOTS.index(slot)
        return not (a & mask), not (b & mask)

    def snapshot(self):
        from pins import INPUTS
        bits,feet = self.inputs()
        a,b = self._aux_read()
        seats = {s:(not (a & (1<<i)),not (b & (1<<i))) for s,i in SEATS}
        return (dict(zip(INPUTS,(x=='1' for x in bits))),feet,seats,
                not (a&AUX_INPUT),not (b&AUX_INPUT))

    def heartbeat(self):
        self.aux[1] ^= AUX_OUTPUT
        self.bus.writeto_mem(AUX_ADDR,0x14,self.aux)

    def brake(self,release):
        self.aux[0] = AUX_OUTPUT if release else 0
        self.bus.writeto_mem(AUX_ADDR,0x14,self.aux)

    def unlock(self,slot,on):
        i = SLOTS.index(slot)
        self.bus.writeto_mem(0x20+i//2,0x14+i%2,b'\x80' if on else b'\x00')

    def enable(self,axis,positive):
        step,direction,en = self.axes[axis]
        step.off()
        d=self.profile['dir'][axis]
        direction.value(d if positive else 1-d)
        en.value(self.profile['z_enable'] if axis=='Z' else 0)

    def pulse(self,axis):
        step=self.axes[axis][0]
        step.on()
        time.sleep_us(10)
        step.off()

    def hold_z(self):
        self.axes['Z'][2].value(self.z_idle)

    def inputs(self):
        banks = []
        for addr in self.banks:
            if self.bus.readfrom_mem(addr, 0, 2) != b'\x7f\x7f':
                raise OSError('MCP reset')
            banks.extend(self.bus.readfrom_mem(addr, 0x12, 2))
        bits = ''.join('0' if byte & (1 << n) else '1' for byte in banks for n in range(7))
        feet = ''.join('0' if p.value() else '1' for p in self.feet) + bits[41]
        return bits, feet

    def raw(self):
        if self.data.value():
            return None
        v = 0
        # Interrupts off only for the high period. Gain 128 on channel A.
        for i in range(25):
            irq = machine.disable_irq()
            try:
                self.clock.on()
                time.sleep_us(1)
                bit = self.data.value()
            finally:
                self.clock.off()
                machine.enable_irq(irq)
            if i < 24:
                v = (v << 1) | bit
            time.sleep_us(1)
        if not self.data.value() or v in (0x7fffff, 0x800000):
            return None
        return v - 16777216 if v & 0x800000 else v

    def weight(self):
        if (config.ZERO_COUNTS is None or not config.COUNTS_PER_G
                or not config.STABILITY_G or config.STABILITY_G <= 0):
            return 'UNCALIBRATED', {}
        samples = []
        start = time.ticks_ms()
        while len(samples) < 5 and time.ticks_diff(time.ticks_ms(), start) < 1000:
            v = self.raw()
            if v is not None:
                samples.append(v)
            time.sleep_ms(2)
        if len(samples) != 5:
            return 'SCALE_TIMEOUT', {}
        return self.evaluate(samples)

    def evaluate(self,samples):
        if config.ZERO_COUNTS is None or not config.COUNTS_PER_G or not config.STABILITY_G or config.STABILITY_G<=0:
            return 'UNCALIBRATED', {}
        samples=[(v-config.ZERO_COUNTS)/config.COUNTS_PER_G for v in samples]
        if max(samples)-min(samples) > config.STABILITY_G:
            return 'UNSTABLE', {}
        g = sorted(samples)[2]
        if g < 0:
            return 'CHECK_ZERO', {}
        # Intake uses hundredths of a kg, with half steps rounded up.
        # Keep the measured mass separate for flight-load checks.
        intake_g = int((g + 5) / 10) * 10
        state = 'OVERWEIGHT' if intake_g > MAX_G else 'WEIGHT'
        return state, {'parcel_mass_g': g, 'intake_mass_g': intake_g}

    def pin_test(self, op, arg):
        # For unpowered logic harnesses only. No remote GPIO passthrough.
        if not config.ALLOW_PIN_TEST or self.key.value():
            return 'TEST_DISABLED', {}
        try:
            if op == 'STEP_TEST':
                step = self.axes[arg][0]
                for _ in range(10):
                    if self.key.value():
                        return 'KEY_RELEASED', {}
                    step.on()
                    time.sleep_ms(2)
                    step.off()
                    time.sleep_ms(3)
            else:
                i = SLOTS.index(arg)
                self.bus.writeto_mem(0x20+i//2, 0x14+i%2, b'\x80')
                for _ in range(10):
                    if self.key.value():
                        return 'KEY_RELEASED', {}
                    time.sleep_ms(5)
        finally:
            self.off()
        return 'PIN_TEST', {'target': arg}

