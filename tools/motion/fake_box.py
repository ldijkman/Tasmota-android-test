"""A pretend IKEA DIRIGERA hub (https + websocket on port 8443) and a pretend Hue Bridge (http), both with motion sensors. For tests only.
start(hue_port, host) -> S; S.ikea(id, isDetected=True) and S.hue(True) change a sensor (the hub also sends the event); S.lamps = what the Hue lamp was told."""
import base64, hashlib, json, os, ssl, subprocess, tempfile, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
D = lambda i, t, **a: {'id': i, 'type': 'sensor', 'deviceType': t, 'isReachable': True, 'lastSeen': '2026-12-30T20:00:00.000Z', 'attributes': dict({'batteryPercentage': 90}, **a), 'capabilities': {'canSend': [], 'canReceive': ['customName']}}
U = '00:17:88:01:02:03:04:05'


class Box:
    def __init__(self):
        self.devs = [dict(D('oc_1', 'lightSensor', customName='Hall', illuminance=40), relationId='oc'), dict(D('oc_2', 'occupancySensor', customName='Hall', model='MYGGSPRAY', isDetected=False), relationId='oc'), D('v1', 'motionSensor', customName='Cellar', model='VALLHORN', isDetected=False), D('d1', 'openCloseSensor', customName='Front door', model='MYGGBETT', isOpen=False)]
        self.motion = False; self.lamp = {'on': False, 'bri': 200, 'reachable': True}; self.lamps = []; self.socks = []; self.asked = []; self.sent = []; self.push = True

    def ikea(self, i, **a):
        next(d for d in self.devs if d['id'] == i)['attributes'].update(a)
        if self.push: self.send({'id': 'e', 'type': 'deviceStateChanged', 'source': 'urn:hub', 'data': {'id': i, 'attributes': a}})

    def send(self, o):
        b = json.dumps(o).encode(); f = bytes([0x81]) + (bytes([len(b)]) if len(b) < 126 else bytes([126]) + len(b).to_bytes(2, 'big')) + b
        for s in list(self.socks):
            try: s.write(f); s.flush()
            except Exception: self.socks.remove(s)

    def hue(self, on): self.motion = on

    def sensors(self):
        at = time.strftime('%Y-%m-%dT%H:%M:%S', time.gmtime())
        return {'1': {'name': 'Daylight', 'type': 'Daylight', 'state': {'daylight': False}, 'config': {}}, '5': {'name': 'Stairs', 'type': 'ZLLPresence', 'productname': 'Hue motion sensor', 'uniqueid': U + '-02-0406', 'state': {'presence': self.motion, 'lastupdated': at}, 'config': {'reachable': True, 'battery': 80}},
                '6': {'name': 'a', 'type': 'ZLLLightLevel', 'uniqueid': U + '-02-0400', 'state': {'lightlevel': 10001}}, '7': {'name': 'b', 'type': 'ZLLTemperature', 'uniqueid': U + '-02-0402', 'state': {'temperature': 2150}}}


def start(hue_port=80, host='127.0.0.1', hub_port=8443):
    B = Box()

    class H(BaseHTTPRequestHandler):
        protocol_version = 'HTTP/1.1'

        def log_message(self, *a): pass

        def out(self, o, c=200): b = json.dumps(o).encode(); self.send_response(c); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

        def body(self): return self.rfile.read(int(self.headers.get('Content-Length') or 0)).decode()

    class Hub(H):
        def do_GET(self):
            if 'websocket' in (self.headers.get('Upgrade') or ''):
                self.wfile.write(('HTTP/1.1 101 Switching Protocols\r\nUpgrade: websocket\r\nConnection: Upgrade\r\nSec-WebSocket-Accept: %s\r\n\r\n' % base64.b64encode(hashlib.sha1((self.headers['Sec-WebSocket-Key'] + '258EAFA5-E914-47DA-95CA-C5AB0DC85B11').encode()).digest()).decode()).encode()); self.wfile.flush(); B.socks.append(self.wfile)
                try:
                    while self.rfile.read(1): pass
                except Exception: pass
                if self.wfile in B.socks: B.socks.remove(self.wfile)
                self.close_connection = True; return
            if 'authorize' in self.path: return self.out({'code': 'abc'})
            if self.path == '/v1/devices': B.asked.append(('hub', time.time())); return self.out(B.devs)
            self.out([])

        def do_POST(self): self.body(); self.out({'access_token': 'TOKEN'} if 'token' in self.path else {})

        def do_PATCH(self): b = self.body(); B.sent.append(('PATCH', self.path, b)); self.out({})

        def do_PUT(self):   # 29.70: /v1/remoteLinks/<id>/targets
            b = self.body(); B.sent.append(('PUT', self.path, b)); q = self.path.split('/')
            if len(q) != 5 or q[2] != 'remoteLinks': return self.out({'error': 'Not Found'}, 404)
            T = json.loads(b)['targetIds']
            for d in B.devs: d['remoteLinks'] = [x for x in d.get('remoteLinks') or [] if x != q[3]] + ([q[3]] if d['id'] in T else [])
            self.out({}, 202)

    class Hue(H):
        def do_GET(self):
            p = self.path.split('/api/')[-1].split('/', 1); q = p[1] if len(p) > 1 else ''
            if self.path.endswith('/config'): return self.out({'bridgeid': 'ECB5FAFFFE000001', 'name': 'Hue Bridge', 'modelid': 'BSB002'})
            if q.startswith('sensors'): B.asked.append(('hue', time.time())); S = B.sensors(); i = q[8:]; return self.out(S.get(i, [{'error': {'type': 3}}]) if i else S)
            if q == 'lights': return self.out({'1': {'name': 'Stairs lamp', 'type': 'Dimmable light', 'state': B.lamp}})
            self.out({})

        def do_PUT(self): b = json.loads(self.body() or '{}'); B.lamp.update({k: v for k, v in b.items() if k in ('on', 'bri')}); 'on' in b and B.lamps.append((b['on'], time.time())); self.out([{'success': {}}])

        def do_POST(self): self.body(); self.out([{'success': {}}])
    d = tempfile.mkdtemp(); subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-keyout', d + '/k', '-out', d + '/c', '-days', '9', '-subj', '/CN=gw2-test'], check=True, stderr=subprocess.DEVNULL)
    x = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); x.load_cert_chain(d + '/c', d + '/k'); a = ThreadingHTTPServer((host, hub_port), Hub); a.daemon_threads = True; a.socket = x.wrap_socket(a.socket, server_side=True); b = ThreadingHTTPServer((host, hue_port), Hue); b.daemon_threads = True
    for s in (a, b): threading.Thread(target=s.serve_forever, daemon=True).start()
    return B
