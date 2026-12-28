"""USB CDC server. Hold KEY on reset for local maintenance REPL."""
import json
import time
import pyb
from machine import Pin
from locker import Controller, decode
from hardware import Hardware


def run():
    port = pyb.USB_VCP()
    port.setinterrupt(-1)
    try:
        device = Controller(Hardware())
    except OSError:
        device = None
    line = bytearray()
    discard = False
    while True:
        if not port.isconnected():
            if device:
                device.io.off()
            line = bytearray()
            discard = False
            time.sleep_ms(100)
            continue
        data = port.read(64)
        if not data:
            time.sleep_ms(2)
            continue
        for ch in data:
            if ch == 10:
                msg = '' if discard else line.decode()
                line, discard = bytearray(), False
                fields = decode(msg)
                if not fields:
                    continue
                try:
                    if fields[1] == 'PING':
                        result = [fields[0], 'OK', 'PONG', {'mode':'bench', 'board':'F411CE'}]
                    elif device is None and fields[1] == 'STOP':
                        result = [fields[0], 'ERR', 'IO_INIT', {}]
                    elif device is None:
                        device = Controller(Hardware())
                        result = device.handle(msg)
                    else:
                        result = device.handle(msg)
                except Exception:
                    if device:
                        device.io.off()
                    result = [fields[0], 'ERR', 'IO_INIT', {}]
                port.send((json.dumps(result)+'\n').encode(), timeout=200)
            elif ch != 13:
                if len(line) >= 96 or ch < 32 or ch > 126:
                    discard = True
                elif not discard:
                    line.append(ch)


if Pin('A0', Pin.IN, Pin.PULL_UP).value():
    run()

