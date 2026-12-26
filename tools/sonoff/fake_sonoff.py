#!/usr/bin/env python3
# Pretend Sonoffs with eWeLink firmware (no real device): mDNS on udp 5353 + http, for EweT.java (PC) and emu/sonoff.py (Android emulator).
#  8081 BASICR4 (key, 'switches' with 4 rows but only outlet 0 is real, auto-off 'pulses')   8082 old BASIC (key, 'switch', 'pulse')
#  8083 4CHR3 (key, 4 outlets)   8084 MINIR2 in DIY mode (no key)
# ZC=1: the mDNS part is done by the python package zeroconf instead of our own.   HALF=1: the first answer has no state.
import base64, hashlib, http.server, json, os, socket, struct, sys, threading, time
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
T = '_ewelink._tcp.local'
def sw(n): return [{'outlet': i, 'switch': 'off'} for i in range(n)]
def pu(n): return [{'outlet': i, 'pulse': 'off', 'switch': 'off', 'width': 500} for i in range(n)]
DEV = {
    '1000000001': dict(port=8081, key='01234567-89ab-cdef-0123-456789abcdef', type='plug', st={'switches': sw(4), 'pulses': pu(4), 'configure': [], 'sledOnline': 'on', 'ssid': 'HomeNet', 'bssid': 'aa:bb', 'rssi': -50, 'fwVersion': '1.1.0'}),
    '1000000002': dict(port=8082, key='aaaaaaaa-89ab-cdef-0123-456789abcdef', type='plug', st={'switch': 'off', 'pulse': 'off', 'pulseWidth': 500, 'startup': 'off', 'rssi': -61, 'fwVersion': '3.5.1'}),
    '1000000003': dict(port=8083, key='bbbbbbbb-89ab-cdef-0123-456789abcdef', type='strip', st={'switches': sw(4), 'pulses': pu(4), 'rssi': -70, 'fwVersion': '3.5.1'}),
    '1000000004': dict(port=8084, key='', type='diy_plug', st={'switch': 'off', 'startup': 'off', 'pulse': 'off', 'pulseWidth': 500, 'ssid': 'HomeNet', 'rssi': -55}),
}
for d in DEV.values(): d.update(seq=1, busy=0, since=0, log=[])
LOCK = threading.RLock()
def aes(key, data, iv, enc):
    c = Cipher(algorithms.AES(hashlib.md5(key.encode()).digest()), modes.CBC(iv)); c = c.encryptor() if enc else c.decryptor()
    return c.update(data) + c.finalize()
def pulse(d):   # auto-off, counted by the Sonoff itself
    s = d['st']
    if 'switches' in s:
        for x, p in zip(s['switches'], s['pulses']):
            if x['switch'] == 'on' and p['pulse'] == 'on' and p['switch'] == 'off' and time.time() - d['since'] > p['width'] / 1000: x['switch'] = 'off'; d['seq'] += 1
    elif s['switch'] == 'on' and s['pulse'] == 'on' and time.time() - d['since'] > s['pulseWidth'] / 1000: s['switch'] = 'off'; d['seq'] += 1
def txt(i):
    d = DEV[i]; pulse(d); t = json.dumps(d['st'], separators=(',', ':')).encode()
    o = {'txtvers': '1', 'id': i, 'type': d['type'], 'apivers': '1', 'seq': str(d['seq'])}
    if d['key']:
        iv, n = os.urandom(16), 16 - len(t) % 16
        o.update(encrypt='true', iv=base64.b64encode(iv).decode()); t = base64.b64encode(aes(d['key'], t + bytes([n]) * n, iv, True))
    for k in range(0, len(t), 240): o['data%d' % (k // 240 + 1)] = t[k:k + 240].decode()
    return o
def nm(s): return b''.join(bytes([len(x)]) + x.encode() for x in s.split('.')) + b'\0'
def rec(n, t, data): return nm(n) + struct.pack('>HHIH', t, 0x8001 if t != 12 else 1, 120, len(data)) + data
SEEN = {}
def reply(q, who):
    n = struct.unpack('>H', q[4:6])[0]; at = 12; want = []
    if q[2] & 0x80: return []
    for _ in range(n):
        p = []
        while q[at]:
            if q[at] & 0xC0: at += 1; break
            p.append(q[at + 1:at + 1 + q[at]].decode()); at += 1 + q[at]
        at += 1; t = struct.unpack('>H', q[at:at + 2])[0]; at += 4; want.append(('.'.join(p).lower(), t))
    out = []
    for i, d in DEV.items():
        inst = 'eWeLink_' + i + '.' + T; r = []
        full = any(w == inst.lower() for w, _ in want); ptr = any(w == T for w, _ in want)
        if not full and not ptr: continue
        r.append(rec(T, 12, nm(inst)))
        if full or not os.environ.get('HALF'):
            r.append(rec(inst, 33, struct.pack('>HHH', 0, 0, d['port']) + nm('eWeLink_' + i + '.local')))
            r.append(rec(inst, 16, b''.join(bytes([len(k + '=' + v)]) + (k + '=' + v).encode() for k, v in txt(i).items())))
        out.append(struct.pack('>HHHHHH', 0, 0x8400, 0, len(r), 0, 0) + b''.join(r))
    return out
def mdns():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind(('', 5353))
    try: s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, socket.inet_aton('224.0.0.251') + socket.inet_aton('0.0.0.0'))
    except OSError as e: print('no multicast', e, flush=True)
    while True:
        q, who = s.recvfrom(9000)
        with LOCK:
            for a in reply(q, who): s.sendto(a, who if who[1] != 5353 else ('224.0.0.251', 5353))
def zc():
    from zeroconf import Zeroconf, ServiceInfo
    z = Zeroconf(); ip = z.interfaces if False else socket.gethostbyname(socket.gethostname()); inf = {}
    def mk(i): return ServiceInfo(T + '.', 'eWeLink_' + i + '.' + T + '.', DEV[i]['port'], properties=txt(i), server='eWeLink_' + i + '.local.', addresses=[socket.inet_aton(ip)])
    for i in DEV: inf[i] = mk(i); z.register_service(inf[i])
    while True:
        time.sleep(.3)
        for i in DEV:
            with LOCK: pulse(DEV[i]); s = DEV[i]['seq']
            if s != SEEN.get(i): SEEN[i] = s; z.update_service(mk(i))
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_POST(self):
        raw = self.rfile.read(int(self.headers['Content-Length'])); b = json.loads(raw); i = next(k for k, d in DEV.items() if d['port'] == self.server.server_port); d = DEV[i]; cmd = self.path.split('/')[-1]
        with LOCK:
            if d['busy']: d['busy'] -= 1; self.close_connection = True; self.connection.setsockopt(socket.SOL_SOCKET, socket.SO_LINGER, struct.pack('ii', 1, 0)); self.connection.close(); return
            err = 0
            if b'\\/' in raw:   # like the real BASIC R4 (26 Dec 2026): it can't read an escaped slash
                a = b'Failed to exec handler'; print(i, '500 escaped slash', flush=True); self.send_response(500); self.send_header('Content-Length', str(len(a))); self.end_headers(); self.wfile.write(a); return
            try:
                if d['key']: x = aes(d['key'], base64.b64decode(b['data']), base64.b64decode(b['iv']), False); p = json.loads(x[:-x[-1]])
                else: p = b['data']
            except Exception: p, err = {}, 401
            if b['deviceid'] != i: err = 400
            if cmd not in d['st']:
                self.send_response(404); self.end_headers(); self.wfile.write(b'This URI does not exist'); return
            if not err:
                d['log'].append((cmd, p)); print(i, cmd, json.dumps(p), flush=True); pulse(d)
                for k, v in p.items():
                    if k == 'switches':
                        for y in v:
                            if y['switch'] == 'on' and d['st']['switches'][y['outlet']]['switch'] != 'on': d['since'] = time.time()
                            d['st']['switches'][y['outlet']]['switch'] = y['switch']
                    else:
                        if k == 'switch' and v == 'on' and d['st']['switch'] != 'on': d['since'] = time.time()
                        d['st'][k] = v
                d['seq'] += 1
            a = json.dumps({'seq': d['seq'], 'sequence': b.get('sequence'), 'error': err}).encode()
        self.send_response(200); self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(a))); self.end_headers(); self.wfile.write(a)
    def do_GET(self):   # for the tests: /hang/3 = hang up 3 times
        d = next(d for d in DEV.values() if d['port'] == self.server.server_port); d['busy'] = int(self.path.split('/')[-1]); self.send_response(200); self.end_headers()
if __name__ == '__main__':
    for d in DEV.values(): threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0', d['port']), H).serve_forever, daemon=True).start()
    print('fake Sonoffs ready', flush=True); (zc if os.environ.get('ZC') else mdns)()
