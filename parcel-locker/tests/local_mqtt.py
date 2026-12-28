"""Optional loopback integration test. No external broker or hardware."""
import asyncio
import socket
import time
import json
from amqtt.broker import Broker
import paho.mqtt.client as mqtt
from test_bridge import bridge, make_bridge, request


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
    finally:
        edge.disconnect()
        fms.disconnect()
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
