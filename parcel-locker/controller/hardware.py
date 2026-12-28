"""WeAct MiniF4 V2.0, STM32F411CEU6, 25 MHz, U3 not fitted."""
import machine
import time
from machine import Pin, SoftI2C
from pins import AXES, FEET, MAX_G, SLOTS, SCL, SDA, DOUT, SCK
import config


class Hardware:
    def __init__(self):
        self.key = Pin('A0', Pin.IN, Pin.PULL_UP)
        self.axes = {}
        for name, step, direction, enable in AXES:
            # Z chain is disconnected on the bench. No ENA logic is safety rated.
            en = Pin(enable, Pin.OUT, value=0 if name == 'Z' else 1)
            self.axes[name] = (Pin(step, Pin.OUT, value=0),
                               Pin(direction, Pin.OUT, value=0), en)
        self.feet = [Pin(p, Pin.IN, Pin.PULL_UP) for p in FEET]
        self.clock = Pin(SCK, Pin.OUT, value=0)
        self.data = Pin(DOUT, Pin.IN, Pin.PULL_UP)
        self.bus = SoftI2C(scl=Pin(SCL), sda=Pin(SDA), freq=100000, timeout=12000)
        self.banks = (0x20, 0x21, 0x22)
        self.off()
        for addr in self.banks:
            self.bus.writeto_mem(addr, 0x14, b'\0\0')       # OLATA/B
            self.bus.writeto_mem(addr, 0x0c, b'\x7f\x7f')  # GPPUA/B
            self.bus.writeto_mem(addr, 0, b'\x7f\x7f')     # IODIRA/B

    def off(self):
        for name, (step, direction, enable) in self.axes.items():
            enable.value(0 if name == 'Z' else 1)
            step.off()
            direction.off()
        for addr in self.banks:
            try:
                self.bus.writeto_mem(addr, 0x14, b'\0\0')
            except OSError:
                pass

    def tray_contacts(self, slot):
        # L23 is not wired on R0. Occupancy alone cannot confirm a seated tray.
        return None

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
                samples.append((v-config.ZERO_COUNTS)/config.COUNTS_PER_G)
            time.sleep_ms(2)
        if len(samples) != 5:
            return 'SCALE_TIMEOUT', {}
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

