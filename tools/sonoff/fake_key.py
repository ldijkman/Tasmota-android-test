#!/usr/bin/env python3
# Runs site/sonoff-key.py against a pretend eWeLink cloud (keys of the first 2 pretend Sonoffs of fake_sonoff.py) and shows the 6 digits. Argument = the password typed (pw is right)
import sys, io, json, threading, http.server, importlib.util, base64, hmac, hashlib, builtins, getpass, re, os, tempfile
os.environ['HOME'] = tempfile.mkdtemp()
sp = importlib.util.spec_from_file_location('sk', os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'site', 'sonoff-key.py')); K = importlib.util.module_from_spec(sp); sp.loader.exec_module(K)
seen = []
class H(http.server.BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def out(self, o):
        b = json.dumps(o).encode(); self.send_response(200); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self):
        b = self.rfile.read(int(self.headers['Content-Length'])); j = json.loads(b); seen.append((self.path, dict(self.headers), b))
        if j['password'] != 'pw': return self.out({'error': 10001, 'msg': 'wrong password'})
        if len([x for x in seen if x[0] == self.path]) == 1: return self.out({'error': 10004, 'data': {'region': 'us'}})
        self.out({'error': 0, 'data': {'at': 'tok', 'region': 'eu', 'user': {'countryCode': '+31'}}})
    def do_GET(self):
        seen.append((self.path, dict(self.headers), b''))
        self.out({'error': 0, 'data': {'thingList': [{'itemType': 1, 'itemData': {'deviceid': '1000000001', 'name': 'Kamer "R4" <b>', 'productModel': 'BASICR4', 'devicekey': '01234567-89ab-cdef-0123-456789abcdef', 'extra': {'uiid': 138}}},
            {'itemType': 1, 'itemData': {'deviceid': '1000000002', 'name': 'Tuin', 'productModel': 'BASIC', 'devicekey': 'aaaaaaaa-89ab-cdef-0123-456789abcdef', 'extra': {'uiid': 1}}}, {'itemType': 3, 'itemData': {'id': 'g'}}]}})
s = http.server.ThreadingHTTPServer(('127.0.0.1', 8097), H); threading.Thread(target=s.serve_forever, daemon=True).start()
op = K.parts
def parts():
    c = op(); [c.API.__setitem__(k, 'http://127.0.0.1:8097') for k in c.API]; c.sign0 = c.sign; return c
K.parts = parts
ans = iter(['me@example.com', '31'])
hold = threading.Event()
def inp(p=''):
    print(p)
    try: return next(ans)
    except StopIteration: hold.wait(100); return ''
builtins.input = inp; K.getpass.getpass = lambda p: sys.argv[1] if len(sys.argv) > 1 else 'pw'
try: K.main()
except K.Stop as e: print('STOP', e)
