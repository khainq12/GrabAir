"""Pi 4 wired Ethernet to a single USB CDC device. No remote GPIO API."""
import json
import logging
import os
import re
import sqlite3
import ssl
import time
from pathlib import Path

SLOTS = ('A1','A2','A3','B1','B2','B3')
DIRECT = {'ping':'PING', 'status':'STATUS', 'weigh':'WEIGH', 'stop':'STOP', 'center':'CENTER', 'check_deck':'CLEAR'}
TARGETED = {'slot_status':'SLOT', 'reserve_inbound':'RESERVE', 'pickup_authorized':'PICKUP',
            'prepare_dispatch':'DISPATCH', 'prepare_receive':'RECEIVE'}
SAFE_NAME = re.compile(r'[a-zA-Z0-9_-]{1,48}')
ACK = {'PING':'PONG', 'STATUS':'STATUS', 'WEIGH':'WEIGHT', 'SLOT':'SLOT', 'STOP':'STOPPED'}
PREFLIGHT = ('RESERVE','PICKUP','DISPATCH','RECEIVE','CENTER','CLEAR')
ALLOWED = {'station_id','event_id','type','issued_at','expires_at','slot_id','order_id','transfer_id','drone_id'}


def validate(job, station, now):
    if not isinstance(job, dict) or set(job)-ALLOWED:
        raise ValueError('bad_schema')
    if job.get('station_id') != station:
        raise ValueError('wrong_station')
    tag = job.get('event_id')
    if not isinstance(tag, str) or not re.fullmatch('[0-9a-f]{16}', tag):
        raise ValueError('bad_id')
    start, end = job.get('issued_at'), job.get('expires_at')
    if type(start) is not int or type(end) is not int or not (start <= now < end and 0 < end-start <= 30):
        raise ValueError('expired_or_clock')
    for k in ('order_id','transfer_id','drone_id'):
        if k in job and (not isinstance(job[k], str) or not SAFE_NAME.fullmatch(job[k])):
            raise ValueError('bad_context')
    kind = job.get('type')
    if not isinstance(kind, str):
        raise ValueError('bad_type')
    if kind in DIRECT and 'slot_id' not in job:
        return DIRECT[kind], '-'
    if kind in TARGETED and job.get('slot_id') in SLOTS:
        if kind != 'slot_status' and 'order_id' not in job:
            raise ValueError('missing_order')
        if kind.startswith('prepare_') and not {'transfer_id','drone_id'} <= set(job):
            raise ValueError('missing_transfer')
        return TARGETED[kind], job['slot_id']
    raise ValueError('unknown_command_or_slot')


class CDC:
    def __init__(self, path):
        self.path, self.dev = path, None

    def send(self, tag, op, arg):
        import serial
        try:
            if self.dev is None:
                self.dev = serial.Serial(self.path, 115200, timeout=0.15, write_timeout=0.5, exclusive=True)
            self.dev.reset_input_buffer()
            frame = ('GA1 %s %s %s\n' % (tag, op, arg)).encode('ascii')
            if self.dev.write(frame) != len(frame):
                raise OSError('short write')
            until = time.monotonic()+2.0
            while time.monotonic()<until:
                line = self.dev.read_until(b'\n', 640)
                if not line.endswith(b'\n'):
                    continue
                try:
                    result = json.loads(line)
                except (ValueError, UnicodeError):
                    continue
                if (isinstance(result, list) and len(result)==4 and result[0]==tag
                        and result[1] in ('OK','ERR') and isinstance(result[2],str)
                        and isinstance(result[3],dict)):
                    return result
            raise TimeoutError('no matching USB reply')
        except (OSError,serial.SerialException):
            if self.dev is not None:
                self.dev.close()
                self.dev = None
            raise


class Bridge:
    def __init__(self, station, db_path, device):
        if not SAFE_NAME.fullmatch(station):
            raise ValueError('invalid station')
        self.station, self.device = station, device
        self.db = sqlite3.connect(db_path)
        self.db.execute('CREATE TABLE IF NOT EXISTS ledger(id TEXT PRIMARY KEY, request TEXT, answer TEXT, created INTEGER)')
        self.db.commit()

    def process(self, job, now=None):
        now = int(time.time()) if now is None else now
        op, arg = validate(job, self.station, now)
        tag = job['event_id']
        key = self.station+'/'+tag
        canonical = json.dumps(job, sort_keys=True, separators=(',',':'))
        reply = {k:job[k] for k in ('station_id','event_id','order_id','transfer_id','slot_id','drone_id','type') if k in job}
        reply.update(timestamp_utc=now, executed=False)
        with self.db:
            self.db.execute('DELETE FROM ledger WHERE created < ?', (now-7*86400,))
            previous = self.db.execute('SELECT request,answer FROM ledger WHERE id=?',(key,)).fetchone()
            if previous:
                if previous[0] != canonical:
                    raise ValueError('id_conflict')
                return json.loads(previous[1]) if previous[1] else dict(reply,status='ERR',code='UNKNOWN_RESULT')
            # Commit before sending. Never retry ambiguous physical operations.
            self.db.execute('INSERT INTO ledger VALUES(?,?,NULL,?)',(key,canonical,now))
        try:
            ack, status, code, payload = self.device.send(tag, op, arg)
            if ack != tag:
                raise OSError('wrong id')
            if status == 'ERR':
                reply.update(status=status, code=code, data=payload)
            elif status != 'OK':
                reply.update(status='ERR',code='UNEXPECTED_REPLY')
            elif (op in PREFLIGHT and code == 'PREFLIGHT' and payload.get('requested') == op
                    and payload.get('executed') is False):
                reply.update(status='PREFLIGHT_ONLY',code=code,data=payload)
            elif op in ACK and code == ACK[op]:
                reply.update(status=status,code=code,data=payload,executed=True)
            else:
                reply.update(status='ERR',code='UNEXPECTED_REPLY')
        except OSError:
            reply.update(status='ERR',code='USB_UNCONFIRMED')
        with self.db:
            self.db.execute('UPDATE ledger SET answer=? WHERE id=?',(json.dumps(reply),key))
        return reply


def client_for(bridge, mqtt):
    prefix = 'grabair/v1/lockers/'+bridge.station
    client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id='locker-'+bridge.station,
                         clean_session=True, protocol=mqtt.MQTTv311)
    client.will_set(prefix+'/availability','offline',qos=1,retain=True)
    client.reconnect_delay_set(1,30)
    def connected(c, userdata, flags, reason_code, properties):
        if reason_code.is_failure:
            logging.error('MQTT connection refused')
            return
        c.subscribe(prefix+'/cmd', qos=1)
        c.publish(prefix+'/availability','online',qos=1,retain=True)
    def message(c, userdata, msg):
        if msg.topic!=prefix+'/cmd' or msg.retain or msg.qos!=1 or len(msg.payload)>1024:
            return
        try:
            job = json.loads(msg.payload)
            result = bridge.process(job)
        except (ValueError, UnicodeError, RecursionError):
            logging.warning('Rejected command')
            return
        c.publish(prefix+'/evt', json.dumps(result,separators=(',',':')),qos=1,retain=False)
    client.on_connect, client.on_message = connected, message
    return client


def main():
    import paho.mqtt.client as mqtt
    env = os.environ
    bridge = Bridge(env['STATION_ID'],env['DB_PATH'],CDC(env['USB_DEVICE']))
    client = client_for(bridge, mqtt)
    tls = ssl.create_default_context(cafile=env['MQTT_CA'])
    tls.minimum_version = ssl.TLSVersion.TLSv1_2
    tls.load_cert_chain(env['MQTT_CERT'], env['MQTT_KEY'])
    client.tls_set_context(tls)
    client.connect_async(env['MQTT_HOST'],int(env.get('MQTT_PORT','8883')),keepalive=30)
    client.loop_forever(retry_first_connection=True)


if __name__=='__main__':
    main()

