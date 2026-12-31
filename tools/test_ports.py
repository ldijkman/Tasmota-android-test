"""29.62: Network scan also looks at port 8080 (Camera Stream) and 8800 (house server). Fake devices on 127.0.0.x, page = PC = phone (Ports.java).
Run: python3 tools/test_ports.py   (needs java + javac for the phone part)"""
import http.server, importlib.util, json, os, socket, socketserver, subprocess, sys, tempfile, threading, time
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); sc = importlib.util.module_from_spec(sp); sys.dont_write_bytecode = True; sp.loader.exec_module(sc)
ST = {'name': 'Camera Stream', 'camera': 'Garden', 'version': '2.38', 'stream': '/stream'}


def serve(ip, port, fn):
    class H(http.server.BaseHTTPRequestHandler):
        def log_message(self, *a): pass
        def do_GET(self):
            try: fn(self)
            except OSError: pass
    s = http.server.ThreadingHTTPServer((ip, port), H); s.daemon_threads = True
    threading.Thread(target=s.serve_forever, daemon=True).start()


def js(o, code=200):
    def f(h):
        b = o if isinstance(o, bytes) else json.dumps(o).encode()
        h.send_response(code); h.send_header('Content-Length', str(len(b))); h.end_headers(); h.wfile.write(b)
    return f


def mjpeg(h):   # another camera: never stops sending
    h.send_response(200); h.end_headers()
    for _ in range(200): h.wfile.write(b'--x\r\n' + b'\xff' * 3000); time.sleep(.05)


serve('127.0.0.2', 8080, lambda h: js(ST if h.path == '/status' else {})(h))
serve('127.0.0.3', 8800, lambda h: js(sc.MANIFEST.encode() if h.path == '/manifest.json' else b'PIN')(h))
serve('127.0.0.4', 8080, js(b'<title>Router</title>'))
serve('127.0.0.4', 8800, js({'short_name': 'Something else'}))
serve('127.0.0.5', 8080, mjpeg)
serve('127.0.0.6', 8080, lambda h: js({k: v for k, v in ST.items() if k != 'camera'})(h))     # before 2.27: no name
CARD = {'id': 'abcdef012345', 'kind': 'phone', 'name': ' Galaxy A40 ', 'net': 'wifi', 'version': '9'}
serve('127.0.0.6', 8800, js(dict(json.loads(sc.MANIFEST), house=CARD)))                                          # both on one phone
q = socket.socket(); q.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); q.bind(('127.0.0.7', 8080)); q.listen(9)    # opens, then hangs up
threading.Thread(target=lambda: [q.accept()[0].close() for _ in range(9)], daemon=True).start()
serve('127.0.0.9', 8800, js(dict(json.loads(sc.MANIFEST), house={'id': '<b>', 'kind': 'evil', 'net': 5, 'name': 'x' * 500})))   # nonsense is dropped
serve('127.0.0.8', 8080, js([1, 2])); serve('127.0.0.8', 8800, js({}, 404))
WANT = {'127.0.0.2': {'stream': 'http://127.0.0.2:8080/stream', 'cam': 'Garden', 'server': 'CameraStream/2.38'},
        '127.0.0.3': {'house': 'http://127.0.0.3:8800/'},
        '127.0.0.6': {'stream': 'http://127.0.0.6:8080/stream', 'server': 'CameraStream/2.38', 'house': 'http://127.0.0.6:8800/',
                      'hid': 'abcdef012345', 'hkind': 'phone', 'hname': 'Galaxy A40', 'hnet': 'wifi'},
        '127.0.0.9': {'house': 'http://127.0.0.9:8800/', 'hname': 'x' * 60}}
bad = n = 0


def ok(what, got, want):
    global bad, n
    n += 1
    if got != want: bad += 1; print('WRONG', what, got, 'want', want)


for i in range(2, 10): ip = '127.0.0.%d' % i; ok('PC ' + ip, sc.doors(ip)[1], WANT.get(ip, {}))
sc.home_range = lambda p: True
r = sc.do_netscan('127.0.0.2-9'); D = {d['ip']: d for d in json.loads(r['body'])['devices']}
for ip in sorted(D): ok('PC scan ' + ip, {k: D[ip][k] for k in ('stream', 'cam', 'server', 'house', 'hid', 'hkind', 'hname', 'hnet') if k in D[ip]}, WANT.get(ip, {}))
ok('PC scan all there', set(WANT) <= set(D), True)
# the real PC house server: its card, and the same program at two addresses
sc.LAN = True
srv = sc.ThreadingHTTPServer(('0.0.0.0', 8811), sc.Handler); threading.Thread(target=srv.serve_forever, daemon=True).start()
a, b = sc.doors('127.0.0.1', house=8811)[1], sc.doors(sc.local_ip(), house=8811)[1]
ok('real card', (a['hid'], a['hkind'], a['hname']), (sc.HOUSE_ID, 'pc', socket.gethostname().split('.')[0][:60]))
ok('two addresses, one id', a['hid'] == b['hid'] and a['house'] != b['house'], True)
print('this computer:', sc.my_nets())
ok('own address known', sc.local_ip() in sc.my_nets(), True)
P = 'nl/dijkman/plafondled'
with tempfile.TemporaryDirectory() as t:
    open(t + '/PortsT.java', 'w').write('package nl.dijkman.plafondled; public class PortsT { public static void main(String[] a){ for (int i=2;i<10;i++) System.out.println("127.0.0."+i+" "+Ports.look("127.0.0."+i)); System.exit(0); } }')
    subprocess.run(['javac', '-nowarn', '-d', t + '/o', '-sourcepath', R + '/tools/java', t + '/PortsT.java', R + '/plafond-led-app/app/src/main/java/' + P + '/Ports.java'], check=True)
    for l in subprocess.run(['java', '-cp', t + '/o', 'nl.dijkman.plafondled.PortsT'], capture_output=True, text=True, check=True).stdout.split('\n'):
        if l: ip, v = l.split(' ', 1); ok('phone ' + ip, json.loads(v) or {}, WANT.get(ip, {}))
print('%d OK, %d wrong' % (n - bad, bad)); sys.exit(bad > 0)
