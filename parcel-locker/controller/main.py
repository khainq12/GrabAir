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
    last=time.ticks_ms()
    try:
        while True:
            if not port.isconnected():
                if device:
                    device.disconnect()
                line = bytearray()
                discard = False
                time.sleep_ms(100)
                continue
            now=time.ticks_ms()
            if device:
                device.tick(time.ticks_diff(now,last))
            last=now
            data = port.recv(64, timeout=0) if port.any() else None
            if not data:
                time.sleep_ms(1)
                continue
            for ch in data:
                if ch == 10:
                    msg = '' if discard else line.decode()
                    line, discard = bytearray(), False
                    fields = decode(msg)
                    if not fields:
                        continue
                    try:
                        if device is None and fields[1] == 'PING':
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
                            device.disconnect()
                        result = [fields[0], 'ERR', 'IO_INIT', {}]
                    response=(json.dumps(result)+'\n').encode()
                    if port.send(response,timeout=25)!=len(response) and device:
                        device.disconnect()
                elif ch != 13:
                    if len(line) >= 96 or ch < 32 or ch > 126:
                        discard = True
                    elif not discard:
                        line.append(ch)
    finally:
        if device:
            device.disconnect()


if Pin('A0', Pin.IN, Pin.PULL_UP).value():
    run()

