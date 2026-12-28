"""Pi 4 wired Ethernet to a single USB CDC device. No remote GPIO API."""
import json
import logging
import os
import re
import sqlite3
import ssl
import secrets
import time
from pathlib import Path

SLOTS = ('A1','A2','A3','B1','B2','B3')
DIRECT = {'ping':'PING', 'status':'STATUS', 'weigh':'WEIGH', 'stop':'STOP', 'center':'CENTER', 'check_deck':'CLEAR'}
TARGETED = {'slot_status':'SLOT', 'reserve_inbound':'RESERVE', 'pickup_authorized':'PICKUP',
            'prepare_dispatch':'DISPATCH', 'prepare_receive':'RECEIVE'}
AUTO = {'auto_ship':'AUTO_SHIP', 'auto_dispatch':'AUTO_SEND', 'auto_receive':'AUTO_RECV',
        'auto_pickup':'AUTO_PICK', 'auto_center':'AUTO_CENTER'}
CONFIRM = {'drop_confirmed':('DROP_AUTH','WAIT_QR'), 'transfer_confirmed':('TRANSFER','HANDOFF')}
CONTEXT = ('slot_id','order_id','transfer_id','drone_id')
SAFE_NAME = re.compile(r'[a-zA-Z0-9_-]{1,48}')
ACK = {'PING':'PONG', 'STATUS':'STATUS', 'WEIGH':'WEIGHT', 'SLOT':'SLOT', 'STOP':'STOPPED'}
PREFLIGHT = ('RESERVE','PICKUP','DISPATCH','RECEIVE','CENTER','CLEAR')
ALLOWED = {'station_id','event_id','type','issued_at','expires_at','slot_id','order_id','transfer_id','drone_id'}


def validate(job, station, now):
    if not isinstance(job, dict) or set(job)-ALLOWED-{'cycle_id'}:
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
    if kind in CONFIRM:
        ref=job.get('cycle_id')
        if not isinstance(ref,str) or not re.fullmatch('[0-9a-f]{16}',ref) or ref==tag:
            raise ValueError('bad_cycle')
        if job.get('slot_id') not in SLOTS or not set(CONTEXT)<=set(job):
            raise ValueError('incomplete_confirmation')
        return CONFIRM[kind][0],ref
    if 'cycle_id' in job:
        raise ValueError('unexpected_cycle')
    if kind in AUTO:
        if kind=='auto_center' and 'slot_id' not in job and 'drone_id' in job:
            return AUTO[kind],'-'
        if kind=='auto_center' or job.get('slot_id') not in SLOTS or 'order_id' not in job:
            raise ValueError('bad_auto')
        if kind!='auto_pickup' and not set(CONTEXT)<=set(job):
            raise ValueError('missing_transfer')
        return AUTO[kind],job['slot_id']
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
        self.active=None
        self.poll_at=0
        # A restarted process has no control lease. Never resume a stored job.
        with self.db:
            for key,raw in self.db.execute("SELECT id,answer FROM ledger WHERE answer IS NOT NULL"):
                row=json.loads(raw)
                if row.get('status')=='RUNNING':
                    row.update(status='ERR',code='UNKNOWN_RESULT',executed=False)
                    self.db.execute('UPDATE ledger SET answer=? WHERE id=?',(json.dumps(row),key))

    def update(self,reply,payload):
        kind=reply['type']
        if (payload.get('cycle_id')!=reply['event_id'] or payload.get('op')!=AUTO[kind]
                or payload.get('slot')!=reply.get('slot_id','-') or type(payload.get('busy')) is not bool
                or not isinstance(payload.get('phase'),str) or not isinstance(payload.get('result'),str)):
            raise OSError('invalid cycle')
        busy=payload['busy']
        done=not busy and payload['phase']=='DONE' and payload['result']=='COMPLETE'
        reply.update(status='RUNNING' if busy else 'OK' if done else 'ERR',executed=done,
                     code=payload['result'] if not busy else payload['phase'],data=payload)
        if busy and self.active and self.active['code']==reply['code']:
            reply['timestamp_utc']=self.active['timestamp_utc']
        else:
            reply.pop('confirmed',None)
        self.active=reply.copy() if busy else None

    def poll(self):
        if not self.active:
            return None
        reply=self.active.copy()
        tag=secrets.token_hex(8)
        reply['timestamp_utc']=int(time.time())
        try:
            ack,state,code,data=self.device.send(tag,'POLL',reply['event_id'])
            if (ack,state,code)!=(tag,'OK','CYCLE'):
                raise OSError('no matching cycle')
            self.update(reply,data)
        except OSError:
            self.active=None
            reply.update(status='ERR',code='USB_UNCONFIRMED',executed=False,data={})
        with self.db:
            self.db.execute('UPDATE ledger SET answer=? WHERE id=?',
                            (json.dumps(reply),self.station+'/'+reply['event_id']))
        return reply

    def service(self,client):
        now=time.monotonic()
        if now<self.poll_at or not self.active:
            return
        self.poll_at=now+.3
        old=self.active['code']
        event=self.poll()
        if event and (old!=event['code'] or event['status']!='RUNNING'):
            client.publish('grabair/v1/lockers/'+self.station+'/evt',json.dumps(event),qos=1,retain=False)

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
            if job['type'] in CONFIRM:
                active=self.active
                if (not active or active['event_id']!=arg or active['code']!=CONFIRM[job['type']][1]
                        or any(job[k]!=active.get(k) for k in CONTEXT)
                        or job['issued_at']<active['timestamp_utc'] or active.get('confirmed')==active['code']):
                    raise ValueError('wrong_handoff')
            if self.active and op in AUTO.values():
                raise ValueError('busy')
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
            elif op in AUTO.values() and code=='CYCLE':
                self.update(reply,payload)
            elif job['type'] in CONFIRM and code=='CYCLE' and payload.get('cycle_id')==arg:
                self.active['confirmed']=self.active['code']
                reply.update(status='OK',code='CONFIRMED',cycle_id=arg)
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
    client.connect(env['MQTT_HOST'],int(env.get('MQTT_PORT','8883')),keepalive=5)
    while client.loop(timeout=.08)==mqtt.MQTT_ERR_SUCCESS:
        if client.is_connected():
            bridge.service(client)
    # Stop renewing the controller lease. systemd may reconnect, never resume.
    raise ConnectionError('MQTT lost')


if __name__=='__main__':
    main()

