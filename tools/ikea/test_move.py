"""29.72 / PC 1.47: the IKEA pairing follows the hub to a new address. Two pretend hubs, each with its own certificate, on 127.0.0.x:8443.
PC program, phone (Ikea.java) and the page (live demo).   python3 tools/ikea/test_move.py   (needs openssl, java, Playwright + Chrome)"""
import http.server, importlib.util, json, os, re, shutil, ssl, subprocess, sys, tempfile, threading, time
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); T = tempfile.mkdtemp(); os.environ['HOME'] = T; ok = bad = 0
def chk(n, c, x=''):
    global ok, bad
    ok += bool(c); bad += not c; print('OK  ' if c else 'FAIL', n, '' if c else str(x)[:500], flush=True)
class Hub:
    def __init__(self, cn):
        self.f = T + '/' + re.sub(r'\W', '', cn); self.seen = []; self.srv = None; self.n = 0; self.press = True
        subprocess.run(['openssl', 'req', '-x509', '-newkey', 'rsa:2048', '-nodes', '-days', '30', '-subj', '/CN=' + cn, '-keyout', self.f + '.k', '-out', self.f + '.c'], check=True, capture_output=True)
    def up(self, ip):
        me = self
        class H(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a): pass
            def out(self, o, c=200): b = json.dumps(o).encode(); self.send_response(c); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
            def do_GET(self):
                me.seen.append((self.path, self.headers.get('Authorization')))
                if 'authorize' in self.path: return self.out({'code': 'c'})
                self.out([{'id': 'x1', 'type': 'light'}] if self.headers.get('Authorization') == 'Bearer ' + me.tok() else {'error': 'no'}, 200 if self.headers.get('Authorization') == 'Bearer ' + me.tok() else 401)
            def do_POST(self): self.rfile.read(int(self.headers.get('Content-Length') or 0)); me.n += 1; self.out({'access_token': me.tok()})
        class S(http.server.ThreadingHTTPServer):
            daemon_threads = True
            def handle_error(self, *a): pass
            def finish_request(self, q, a):
                q.settimeout(5); c = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER); c.load_cert_chain(me.f + '.c', me.f + '.k'); H(c.wrap_socket(q, server_side=True), a, self)
        self.srv = S((ip, 8443), H); threading.Thread(target=self.srv.serve_forever, daemon=True).start(); return self
    def tok(self): return os.path.basename(self.f) + 'TOKEN%d' % self.n
    def down(self): self.srv.shutdown(); self.srv.server_close()
mine, other, tv = Hub('gw2-aaaa1111'), Hub('gw2-bbbb2222'), Hub('tv.local')
def run(name, pair, req, where, find, door, forget, wait):
    print('---', name); A, B, C, E = ('127.0.0.%d' % i for i in (2, 3, 4, 9)); mine.up(A); tv.up(E); mine.seen.clear(); other.seen.clear()
    chk('door: own hub before pairing = hub', door(A) == 'hub', door(A)); chk('door: something else = tls', door(E) == 'tls', door(E)); chk('door: nothing', door('127.0.0.7') == '', door('127.0.0.7'))
    pair(A); chk('paired, answers', 'x1' in req(A), req(A)); chk('door: mine', door(A) == 'mine')
    # a new router: our hub gets B, somebody else's hub gets the old address
    mine.down(); other.up(A); mine.up(B); x = req(A); chk('another hub at the old address: refused', 'certificate changed' in x, x)
    req(A); wait(lambda: where(A)['ip'] == B); w = where(A); chk('found at the new address by itself', w == {'ip': B, 'paired': True}, w)
    chk('the old address keeps working (rules, scenes)', 'x1' in req(A), req(A)); chk('the new one too', 'x1' in req(B), req(B))
    chk('the other hub never got a question or token', not other.seen, other.seen)
    # another new address, now found with a scan or with typing the address
    mine.down(); mine.up(C); w = where(C); chk('typed address: known at once', w == {'ip': C, 'paired': True}, w)
    chk('both older addresses follow', where(A)['ip'] == C and where(B)['ip'] == C, (where(A), where(B)))
    f = {h['ip']: h for h in find('127.0.0.')}; chk('find: 3 answers, one is ours', set(f) == {A, C, E} and f[C]['mine'] and not f[A]['mine'] and f[A]['cn'] and not f[E]['cn'], f)
    w = where(A); chk('the old address is still ours, not the other hub', w['ip'] == C, w); w = where(E); chk('a TV is not paired', not w['paired'], w)
    # back to its first address
    mine.down(); other.down(); mine.up(A); req(C); req(C); wait(lambda: where(C)['ip'] == A); chk('back at the first address', where(C)['ip'] == A and where(A)['ip'] == A and where(B)['ip'] == A and 'x1' in req(B), (where(C), where(A), where(B)))
    pair(A); chk('pair again: the new token everywhere', 'x1' in req(A) and 'x1' in req(C), (req(A), req(C)))
    other.up(B); pair(B); chk('a second hub beside it', 'x1' in req(B) and 'x1' in req(A) and where(A)['ip'] == A and where(B)['ip'] == B, (where(A), where(B)))
    forget(A); chk('forget: gone at every address, the other stays', not where(C)['paired'] and 'not paired' in req(A) and where(B)['paired'], (where(C), req(A)))
    chk('after forget the door says hub', door(A) == 'hub', door(A)); chk('our token only went to our hub', all(t in (None,) or t.startswith('Bearer gw2aaaa') for p, t in mine.seen) and all(t is None or t.startswith('Bearer gw2bbbb') for p, t in other.seen), other.seen)
    # one hub at two addresses (cable + Wi-Fi): stays at one, and takes the other when that one is gone
    pair(A); a = mine.srv; mine.up(C); w = [f['mine'] for f in find('127.0.0.') if f['ip'] in (A, C)]; chk('two addresses: both ours, stays at the first', w == [True, True] and where(A)['ip'] == A and where(C)['ip'] == A, (w, where(A), where(C)))
    find('127.0.0.'); chk('after another scan still the first', where(C)['ip'] == A, where(C)); a.shutdown(); a.server_close(); find('127.0.0.'); chk('the first is gone: the second', where(A)['ip'] == C and 'x1' in req(A), where(A))
    for h in (mine, other, tv): h.down()
def wait(f):
    e = time.time() + 40
    while time.time() < e and not f(): time.sleep(.3)
sys.dont_write_bytecode = True; sp = importlib.util.spec_from_file_location('sc', R + '/pc/scan-control.py'); sc = importlib.util.module_from_spec(sp); sp.loader.exec_module(sc); J = lambda r: json.loads(r['body']) if r['ok'] else r['body']
def pair(ip): a = sc.ikea_pair_start(ip); b = sc.ikea_pair_finish(ip); assert a['ok'] and J(b)['paired'], (a, b)
run('PC', pair, lambda ip: sc.ikea_request(ip, 'GET', '/v1/devices', None)['body'], lambda ip: J(sc.ikea_where(ip)), lambda p: J(sc.ikea_find(p))['hubs'], sc.ikea_door, sc.ikea_forget, wait)
if os.name != 'nt': chk('file only for this user', oct(os.stat(sc.IKEAF).st_mode)[-3:] == '600')
mine.up('127.0.0.2'); pair('127.0.0.2'); n = len(mine.seen); sc.IKEA.clear(); sc.ikea_load(); chk('after a restart still paired', J(sc.ikea_where('127.0.0.2'))['paired'])
sc.home_range = lambda p: True; d = {x['ip']: x for x in json.loads(sc.do_netscan('127.0.0.2-9')['body'])['devices']}; chk('network scan: ikea mine', d['127.0.0.2'].get('ikea') == 'mine', d); mine.down()
# the phone: the real Ikea.java with small stand-ins
S = T + '/s'; K = S + '/nl/dijkman/plafondled'; os.makedirs(K); os.makedirs(S + '/android/util'); os.makedirs(S + '/android/content')
for x in ('Context', 'SharedPreferences'): shutil.copy(R + '/tools/java/android/content/%s.java' % x, S + '/android/content/')
shutil.copytree(R + '/tools/java/org', S + '/org')
j = open(R + '/plafond-led-app/app/src/main/java/nl/dijkman/plafondled/Ikea.java', encoding='utf-8').read(); assert j.count('return a == 10 ||') == 1
open(K + '/Ikea.java', 'w', encoding='utf-8').write(j.replace('return a == 10 ||', 'return a == 127 || a == 10 ||'))
open(S + '/android/util/Base64.java', 'w').write('package android.util; public class Base64 { public static final int URL_SAFE=8, NO_WRAP=2, NO_PADDING=1; public static String encodeToString(byte[] b, int f) { return (f & 8) != 0 ? java.util.Base64.getUrlEncoder().withoutPadding().encodeToString(b) : java.util.Base64.getEncoder().encodeToString(b); } }')
open(K + '/Home.java', 'w').write('package nl.dijkman.plafondled; class Home { static void check(String h) { } } class BuildConfig { static final String VERSION_NAME = "t"; }')
open(K + '/T.java', 'w').write('''package nl.dijkman.plafondled; import java.io.*; import android.content.Context;
public class T { public static void main(String[] a) throws Exception { Context c = new Context(); BufferedReader r = new BufferedReader(new InputStreamReader(System.in)); String l;
 while ((l = r.readLine()) != null) { String[] q = l.split(" "); String o; try { switch (q[0]) {
  case "start": Ikea.pairStart(c, q[1]); o = "ok"; break; case "finish": o = "" + Ikea.pairFinish(c, q[1], "t"); break; case "req": o = Ikea.request(c, q[1], "GET", "/v1/devices", null)[1]; break;
  case "where": o = Ikea.where(c, q[1]).toString(); break; case "find": o = Ikea.find(c, q[1]).toString(); break; case "door": o = Ikea.door(c, q[1]); break; default: Ikea.forget(c, q[1]); o = ""; } } catch (Exception e) { Throwable t = e; while (t.getCause() != null) t = t.getCause(); o = "ERR " + e + " " + t; }
  System.out.println(o.replace("\\n", " ")); System.out.flush(); } System.exit(0); } }''')
subprocess.run(['javac', '-nowarn', '-encoding', 'UTF-8', '-d', T + '/o', '-sourcepath', S, K + '/T.java', K + '/Home.java'], check=True)
P = subprocess.Popen(['java', '-cp', T + '/o', 'nl.dijkman.plafondled.T'], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
def ask(*q): P.stdin.write(' '.join(q) + '\n'); P.stdin.flush(); return P.stdout.readline().rstrip('\n')
def jpair(ip): a = ask('start', ip); b = ask('finish', ip); assert (a, b) == ('ok', 'true'), (a, b)
run('phone', jpair, lambda ip: ask('req', ip), lambda ip: json.loads(ask('where', ip)), lambda p: json.loads(ask('find', p)), lambda ip: ask('door', ip), lambda ip: ask('forget', ip), wait); P.stdin.close()
# the page, in the live demo
print('--- page'); D = T + '/demo'; A = R + '/plafond-led-app/app/src/main/assets'; os.makedirs(D)
for f in os.listdir(A):
    if f.endswith('.js'): shutil.copy(A + '/' + f, D)
shutil.copy(R + '/demo/demo-bridge.js', D); h = open(A + '/index.html', encoding='utf-8').read(); open(D + '/index.html', 'w', encoding='utf-8').write(h.replace('<script>', '<script src="demo-bridge.js"></script>\n<script>', 1))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox', '--allow-file-access-from-files']); g = b.new_page(viewport={'width': 412, 'height': 900}); E = []; g.on('pageerror', lambda e: E.append(str(e)))
    g.add_init_script("localStorage.setItem('tas_tips_seen','1')"); g.goto('file://' + D + '/index.html'); time.sleep(7); ev = g.evaluate
    def scan(): ev("openSheet('net')"); time.sleep(.4); g.click('#netGo'); g.wait_for_selector('#netOut .net-row', timeout=20000); time.sleep(.6); return g.locator('.net-row', has_text='gw2-demo').inner_text()
    t = scan(); chk('scan: IKEA DIRIGERA hub, yours', 'IKEA DIRIGERA hub' in t and '✓ your IKEA hub' in t, t)
    if os.environ.get('SHOT'): g.locator('.net-row', has_text='gw2-demo').scroll_into_view_if_needed(); g.screenshot(path=os.environ['SHOT'] + '/net.png')
    chk('the Pi is still a house server', 'House server on a PC' in g.inner_text('#netOut'))
    ev("ikeaForget()"); t = scan(); chk('not paired: button', 'Use this hub' in t, t); g.locator('.net-row', has_text='gw2-demo').locator('button').click(); time.sleep(1); t = g.inner_text('#ikeaBox'); chk('opens the IKEA screen with Pair', 'Pair' in t and '10.10.100.60' in t, t[:300])
    g.locator('#ikeaBox button', has_text='Pair').first.click(); g.wait_for_function("ikeaPaired()", timeout=20000); time.sleep(2)
    # the hub moves: Tasmota.ikeaWhere tells the new address
    ev("()=>{const T=window.Tasmota,o={ikea:T.ikea,ikeaPaired:T.ikeaPaired},H='10.10.100.60',N='10.10.100.77';T.ikeaPaired=ip=>o.ikeaPaired(H);T.ikea=(ip,a,b,c,d)=>o.ikea(H,a,b,c,d);const q=appCall;appCall=function(f,a,t){return f==='ikeaWhere'?Promise.resolve({ip:N,paired:true}):q(f,a,t)};closeSheet();ikeaWhAt=0;ikeaAt=0}")
    time.sleep(22); chk('the page takes the new address, cards stay', ev("IKEA.ip+JSON.parse(localStorage.tas_ikea).ip") == '10.10.100.77' * 2 and ev("document.querySelectorAll('.ikea-dev').length") > 3, ev("[IKEA.ip,document.querySelectorAll('.ikea-dev').length]"))
    ev("delete window.Tasmota.ikeaWhere"); chk('an older server without ikeaWhere: no error', ev("ikeaWhere()") is False)
    ev("()=>{netLast={devices:[{ip:'10.0.0.5',kind:'other',ikea:'tls',dns:'nas.lan'},{ip:'10.0.0.6',kind:'web',web:true,ikea:'tls',mdns:'gw2-zz.local'}]}}"); t = ev("netOut()"); chk('a NAS on 8443 is not a hub, a gw2- name is', t.count('IKEA DIRIGERA hub') == 1, t[:400]); chk('no page errors', not E, E); b.close()
print('%d OK, %d wrong' % (ok, bad)); sys.exit(bad > 0)
