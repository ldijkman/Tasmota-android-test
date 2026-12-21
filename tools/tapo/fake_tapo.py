# Fake Tapo P110 speaking KLAP v2 (device side), like python-kasa's test device. Account luberth@example.com / "secret pw".
import hashlib, os, json, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from cryptography.hazmat.primitives.ciphers import Cipher, algorithms, modes
from cryptography.hazmat.primitives import padding
sha256 = lambda b: hashlib.sha256(b).digest(); sha1 = lambda b: hashlib.sha1(b).digest()
AUTH = sha256(sha1(b'luberth@example.com') + sha1(b'secret pw'))
S = {}; DEV = {'device_on': False, 'model': 'P110', 'type': 'SMART.TAPOPLUG', 'mac': 'AA-BB-CC-11-22-33', 'nickname': 'UGx1ZyAx', 'fw_ver': '1.3.1 Build 240621', 'rssi': -51}
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def reply(self, code, body=b'', cookie=None):
        self.send_response(code)
        if cookie: self.send_header('Set-Cookie', cookie)
        self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
    def do_POST(self):
        body = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        ck = (self.headers.get('Cookie') or '').replace('TP_SESSIONID=', '')
        if self.path == '/app/handshake1':
            sid = os.urandom(8).hex(); rs = os.urandom(16); S[sid] = {'l': body, 'r': rs}
            return self.reply(200, rs + sha256(body + rs + AUTH), 'TP_SESSIONID=%s;TIMEOUT=86400' % sid)
        s = S.get(ck)
        if not s: return self.reply(403)
        if self.path == '/app/handshake2':
            if body != sha256(s['r'] + s['l'] + AUTH): return self.reply(401)
            ls = s['l'] + s['r'] + AUTH; iv = sha256(b'iv' + ls)
            s.update(key=sha256(b'lsk' + ls)[:16], iv=iv[:12], sig=sha256(b'ldk' + ls)[:28], ok=True)
            return self.reply(200)
        if self.path.startswith('/app/request?seq=') and s.get('ok'):
            seq = int(self.path.split('=')[1]); sq = seq.to_bytes(4, 'big', signed=True)
            if body[:32] != sha256(s['sig'] + sq + body[32:]): return self.reply(400)
            d = Cipher(algorithms.AES(s['key']), modes.CBC(s['iv'] + sq)).decryptor(); u = padding.PKCS7(128).unpadder()
            q = json.loads(u.update(d.update(body[32:]) + d.finalize()) + u.finalize())
            m = q.get('method')
            if m == 'get_device_info': r = {'error_code': 0, 'result': DEV}
            elif m == 'set_device_info': DEV.update(q.get('params', {})); r = {'error_code': 0}
            elif m == 'get_energy_usage': r = {'error_code': 0, 'result': {'current_power': 18500 if DEV['device_on'] else 0, 'today_energy': 142, 'month_energy': 3100}}
            else: r = {'error_code': -1002}
            if 'terminal_uuid' not in q: r = {'error_code': -1008}
            p = padding.PKCS7(128).padder(); pt = p.update(json.dumps(r).encode()) + p.finalize()
            e = Cipher(algorithms.AES(s['key']), modes.CBC(s['iv'] + sq)).encryptor()
            return self.reply(200, os.urandom(32) + e.update(pt) + e.finalize())
        self.reply(404)
ThreadingHTTPServer(('127.0.0.1', 80), H).serve_forever()
