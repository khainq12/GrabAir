"""Optional loopback integration test. No external broker or hardware."""
import asyncio
import socket
import time
import json
from amqtt.broker import Broker
import paho.mqtt.client as mqtt
from test_bridge import bridge, make_bridge, request
from test_cycle import Rig, PROFILE
from unittest.mock import patch
import config


def simulate(port):
    system=make_bridge()
    edge=bridge.client_for(system,mqtt)
    fms=mqtt.Client(mqtt.CallbackAPIVersion.VERSION2,client_id='fms-test')
    prefix='grabair/v1/lockers/GA06/'
    states=[]
    replies=[]
    def on_message(client,data,msg):
        if msg.topic.endswith('/evt'):
            replies.append(json.loads(msg.payload))
        else:
            states.append(msg.payload)
    fms.on_message=on_message
    try:
        fms.connect('127.0.0.1',port)
        fms.subscribe(prefix+'evt',qos=1)
        fms.subscribe(prefix+'availability',qos=1)
        edge.connect('127.0.0.1',port)
        until=time.monotonic()+8
        sent=False
        while time.monotonic()<until and len(replies)<3:
            edge.loop(timeout=.02)
            fms.loop(timeout=.02)
            if b'online' in states and not sent:
                job=request(1,'status')
                for cmd in (job,job,request(2,'center')):
                    fms.publish(prefix+'cmd',json.dumps(cmd),qos=1)
                sent=True
        assert [r['code'] for r in replies]==['STATUS','STATUS','PREFLIGHT'],replies
        assert replies[0]==replies[1] and not replies[-1]['executed']
        assert len(system.device.dev.frames)==2
        print('Loopback MQTT + simulated USB passed. 3 replies, 2 USB transactions.')
        board=system.device.dev.board
        with patch.multiple(config,AUTO_ENABLED=True,PROFILE=PROFILE,STABILITY_G=1,
                            ZERO_COUNTS=0,COUNTS_PER_G=1):
            for start,kind,op,drone in [(10,'auto_ship','AUTO_SHIP','D1'),(20,'auto_receive','AUTO_RECV','D2')]:
                replies.clear()
                io=board.io=Rig('B2',op,1710)
                ctx=dict(slot_id='B2',order_id='o1',transfer_id='leg'+drone,drone_id=drone)
                job=request(start,kind,**ctx)
                fms.publish(prefix+'cmd',json.dumps(job),qos=1)
                ctx.update(cycle_id=job['event_id'])
                seen=set()
                deadline=time.monotonic()+15
                while time.monotonic()<deadline:
                    edge.loop(timeout=.005)
                    fms.loop(timeout=.005)
                    # Run a simulated board, no GPIO. Poll only from the Pi service.
                    board.tick(10)
                    board.tick(10)
                    system.service(edge)
                    for msg in replies:
                        if msg['event_id']!=ctx['cycle_id'] or msg['code'] in seen:
                            continue
                        phase=msg['code']
                        seen.add(phase)
                        assert msg['status']!='ERR',msg
                        if phase in ('WAIT_QR','HANDOFF'):
                            if phase=='HANDOFF':
                                assert io.carry and io.pos['D']==6
                                io.box=op=='AUTO_RECV'
                            typ='drop_confirmed' if phase=='WAIT_QR' else 'transfer_confirmed'
                            req=request(start+(1 if phase=='WAIT_QR' else 2),typ,**ctx)
                            fms.publish(prefix+'cmd',json.dumps(req),qos=1)
                    if 'COMPLETE' in seen:
                        break
                assert {'HANDOFF','COMPLETE'}<=seen and ('WAIT_QR' in seen)==(drone=='D1'),replies
                assert io.box==(drone=='D2') and not io.carry and io.halt
                assert replies[-1]['executed'] and replies[-1]['drone_id']==drone
                print(drone,kind,'MQTT to USB with confirmed handoff: OK')
    finally:
        # Drain QoS 1 PUBACKs before closing both loopback sockets.
        for _ in range(25):
            edge.loop(timeout=.01)
            fms.loop(timeout=.01)
        fms.disconnect()
        time.sleep(.1)
        edge.disconnect()
        time.sleep(.1)
        system.db.close()


async def run():
    with socket.socket() as s:
        s.bind(('127.0.0.1',0))
        port=s.getsockname()[1]
    server=Broker({'listeners':{'default':{'type':'tcp','bind':'127.0.0.1:'+str(port)}},
                   'plugins':{'amqtt.plugins.authentication.AnonymousAuthPlugin':{'allow_anonymous':True}}})
    await server.start()
    try:
        await asyncio.to_thread(simulate,port)
    finally:
        await server.shutdown()


if __name__=='__main__':
    asyncio.run(run())
