# Fake older Tapo P110 (device side): the "AES" login (handshake + securePassthrough + login_device), like python-kasa's AesTransport
# describes it. Account luberth@example.com / "secret pw". Usage: fake_tapo_aes.py [ip] [mode]
#   mode: 2 (login version 2, password2) | 1 (login version 1, password) | blocked (new firmware: refuses other apps)
import base64, hashlib, json, os, sys, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from cryptography.hazmat.primitives.asymmetric import padding as ap
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding, serialization
IP = sys.argv[1] if len(sys.argv) > 1 else '127.0.0.1'; MODE = sys.argv[2] if len(sys.argv) > 2 else '2'
h = lambda s: base64.b64encode(hashlib.sha1(s).hexdigest().encode()).decode()
UN = h(b'luberth@example.com'); PW = h(b'secret pw') if MODE == '2' else base64.b64encode(b'secret pw').decode()
S = {}; DEV = {'device_on': False, 'model': 'P110', 'type': 'SMART.TAPOPLUG', 'mac': 'AA-BB-CC-11-22-' + IP.split('.')[-1].zfill(2)[-2:], 'nickname': 'T2xkIHBsdWc=', 'fw_ver': '1.2.3 Build 230425', 'rssi': -51}
LIFE = int(os.environ.get('LIFE', '9999'))   # messages per session, then error 9999
class H(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    def log_message(self, *a): pass
    def reply(self, o, cookie=None, code=200):
        b = json.dumps(o).encode(); self.send_response(code)
        if cookie: self.send_header('Set-Cookie', cookie)
        self.send_header('Content-Type', 'application/json'); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        raw = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        if self.path.startswith('/app/'): return self.reply({}, code=403 if MODE == 'blocked' else 404)
        if self.headers.get('Content-Type') != 'application/json' or b'\\/' in raw: return self.reply({'error_code': -1003})
        q = json.loads(raw)
        if MODE == 'blocked': return self.reply({'error_code': 1003})
        if q['method'] == 'handshake':
            pub = serialization.load_pem_public_key(q['params']['key'].encode()); k = os.urandom(32); sid = os.urandom(8).hex()
            S[sid] = {'k': k, 'tok': None, 'n': 0, 'dead': False}
            return self.reply({'error_code': 0, 'result': {'key': base64.b64encode(pub.encrypt(k, ap.PKCS1v15())).decode()}}, 'TP_SESSIONID=%s;TIMEOUT=1440' % sid)
        s = S.get((self.headers.get('Cookie') or '').replace('TP_SESSIONID=', ''))
        if not s or s['dead'] or s['n'] >= LIFE: return self.reply({'error_code': 9999})
        c = Cipher(algorithms.AES(s['k'][:16]), modes.CBC(s['k'][16:])); d = c.decryptor(); u = padding.PKCS7(128).unpadder()
        m = json.loads(u.update(d.update(base64.b64decode(q['params']['request'])) + d.finalize()) + u.finalize())
        if m['method'] == 'login_device':
            P = m['params']
            if P.get('username') == UN and P.get('password2' if MODE == '2' else 'password') == PW: s['tok'] = os.urandom(16).hex().upper(); r = {'error_code': 0, 'result': {'token': s['tok']}}
            else: s['dead'] = True; r = {'error_code': -1501}
        elif not s['tok'] or self.path != '/app?token=' + s['tok']: return self.reply({'error_code': 9999})
        else:
            s['n'] += 1
            if m['method'] == 'get_device_info': r = {'error_code': 0, 'result': DEV}
            elif m['method'] == 'set_device_info': DEV.update(m.get('params', {})); r = {'error_code': 0}
            elif m['method'] == 'get_energy_usage': r = {'error_code': 0, 'result': {'current_power': 18500 if DEV['device_on'] else 0, 'today_energy': 142}}
            else: r = {'error_code': -1002}
        p = padding.PKCS7(128).padder(); e = c.encryptor()
        self.reply({'error_code': 0, 'result': {'response': base64.b64encode(e.update(p.update(json.dumps(r).encode()) + p.finalize()) + e.finalize()).decode()}})
ThreadingHTTPServer((IP, 80), H).serve_forever()
