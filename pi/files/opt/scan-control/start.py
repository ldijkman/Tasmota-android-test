"""Starts the Scan & Control house server on the Raspberry Pi. No PIN yet: first a welcome page where you choose one."""
import importlib.util, ipaddress, json, os, re, socket, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__)); PROG = os.path.join(HERE, 'scan-control.py')
PORT = int(os.environ.get('SC_PORT') or 8800)


def server():
    """the real program takes over this process"""
    os.execv(sys.executable, [sys.executable, PROG, '--lan', '--no-open', '--port', str(PORT)])


PAGE = """<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Welcome · Scan & Control</title><meta name="theme-color" content="#0e1525"><link rel="icon" href="/icon-180.png"><style>
*{box-sizing:border-box}body{margin:0;min-height:100vh;display:grid;place-items:center;padding:24px 16px;background:radial-gradient(900px 500px at 50% -80px,#2b2a2c,#0e1525 70%);color:#e8e4da;font:17px/1.5 system-ui,sans-serif}
main{width:min(430px,100%);text-align:center}
.lg{width:112px;height:112px;border-radius:26px;display:block;margin:0 auto 12px;box-shadow:0 0 60px rgba(240,166,48,.35)}
h1{font-size:2rem;line-height:1.15;margin:0;color:#fff;letter-spacing:-.01em}h1 b{color:#f0a630}
.sub{color:#a3abbd;margin:4px 0 20px}
form,.ok{background:#16203a;border:1px solid #26345a;border-radius:18px;padding:22px 20px;text-align:left}
h2{font-size:1.15rem;margin:0 0 4px;color:#fff}form p{color:#a3abbd;margin:0 0 14px;font-size:.95rem}
label{display:block;font-weight:600;margin:12px 0 5px}
input{width:100%;font:700 1.6rem system-ui;letter-spacing:.35em;text-align:center;padding:10px;border-radius:12px;border:2px solid #3a4a78;background:#0e1525;color:#fff}
input:focus{outline:0;border-color:#f0a630}
button{margin-top:18px;width:100%;padding:14px;border:0;border-radius:12px;background:#f0a630;color:#111;font:800 1.08rem system-ui;cursor:pointer}button:disabled{opacity:.55}
.err{color:#ff9a9a;font-weight:700;min-height:1.5em;margin-top:10px;text-align:center}
.ft{color:#8b94a9;font-size:.85rem;margin-top:16px}.ok{display:none;text-align:center}
.sp{width:34px;height:34px;margin:0 auto 12px;border-radius:50%;border:4px solid #26345a;border-top-color:#f0a630;animation:r 1s linear infinite}@keyframes r{to{transform:rotate(1turn)}}
</style></head><body><main><img class="lg" src="/icon-180.png" alt=""><h1>Scan <b>&amp;</b> Control</h1><div class="sub">House server on your Raspberry Pi</div>
<form id="f"><h2>Welcome! Choose a PIN</h2><p>Every phone, tablet and PC at home asks for it once. 4 to 8 digits. Write it down.</p>
<label for="a">PIN</label><input id="a" type="password" inputmode="numeric" maxlength="8" autocomplete="off" autofocus required>
<label for="b">PIN again</label><input id="b" type="password" inputmode="numeric" maxlength="8" autocomplete="off" required>
<button id="go">Start the house server</button><div class="err" id="e" role="alert"></div></form>
<div class="ok" id="ok"><div class="sp"></div><h2>Starting your house server</h2><span id="st">A few seconds ...</span></div>
<div class="ft" id="tz"></div></main><script>
var $=function(i){return document.getElementById(i)},z='';try{z=Intl.DateTimeFormat().resolvedOptions().timeZone||''}catch(x){}
if(z)$('tz').textContent='Time zone: '+z+' (from this device)';
$('f').onsubmit=function(ev){ev.preventDefault();var a=$('a').value,b=$('b').value;$('e').textContent='';
if(!/^[0-9]{4,8}$/.test(a)){$('e').textContent='4 to 8 digits, please.';return}
if(a!==b){$('e').textContent='The two PINs are not the same.';return}
$('go').disabled=true;var r=new XMLHttpRequest();r.open('POST','/setup');r.setRequestHeader('Content-Type','application/json');r.setRequestHeader('X-Setup','1');
r.onload=function(){if(r.status===200||r.status===409)wait();else{$('go').disabled=false;$('e').textContent='That did not work ('+r.status+'). Try again.'}};
r.onerror=function(){$('go').disabled=false;$('e').textContent='No answer from the Pi. Try again.'};r.send(JSON.stringify({pin:a,tz:z}))};
function wait(){$('f').style.display='none';$('ok').style.display='block';var n=0,t=setInterval(function(){n++;if(n==20)$('st').textContent='It fetches the newest screens, a moment ...';
var q=new XMLHttpRequest();q.open('GET','/manifest.json?'+n);q.timeout=2500;q.onload=function(){try{if(!JSON.parse(q.responseText).house.setup){clearInterval(t);location.replace('/')}}catch(x){}};q.send()},1500)}
</script></body></html>"""


def welcome(sc):
    from http.server import BaseHTTPRequestHandler
    done = threading.Event(); lock = threading.Lock()

    class H(BaseHTTPRequestHandler):
        server_version = 'ScanControl'; sys_version = ''; timeout = 20
        def log_message(self, *a): pass
        def ok(self):
            """only from home, and only by an address or this Pi's own name (guards against DNS tricks)"""
            try: ip = ipaddress.ip_address(self.client_address[0])
            except ValueError: return False
            if not (ip.is_private or ip.is_loopback or ip in ipaddress.ip_network('100.64.0.0/10')): return False
            h = re.sub(r':\d+$', '', self.headers.get('Host') or '').lower().rstrip('.')
            try: ipaddress.ip_address(h); return True
            except ValueError: return h.split('.')[0] in (socket.gethostname().split('.')[0].lower(), 'localhost', 'scan-control')
        def out(self, code, body, kind='text/html; charset=utf-8', extra=()):
            body = body if isinstance(body, bytes) else body.encode()
            self.send_response(code)
            for k, v in (('Content-Type', kind), ('Content-Length', str(len(body))), ('Cache-Control', 'no-store'), ('X-Frame-Options', 'DENY'), *extra): self.send_header(k, v)
            self.end_headers(); self.wfile.write(body)
        def do_GET(self):
            if not self.ok(): return self.out(403, 'forbidden')
            p = self.path.split('?')[0]
            if p == '/manifest.json':
                j = json.loads(sc.MANIFEST); j['house'] = dict(sc.house_card(self.connection.getsockname()[0]), setup=True)
                return self.out(200, json.dumps(j), 'application/manifest+json')
            m = re.fullmatch(r'/icon-(180|192|512)\.png', p)
            if m: return self.out(200, sc.icon_png(int(m.group(1))), 'image/png')
            if p != '/': return self.out(302, '', extra=(('Location', '/'),))
            self.out(200, PAGE)
        def do_POST(self):
            if not self.ok() or self.headers.get('X-Setup') != '1': return self.out(403, '{}', 'application/json')
            try:
                n = int(self.headers.get('Content-Length') or 0)
                if not 0 < n <= 2000: raise ValueError
                q = json.loads(self.rfile.read(n)); pin, tz = str(q.get('pin', '')), str(q.get('tz', ''))[:64]
            except Exception: return self.out(400, '{}', 'application/json')
            if not re.fullmatch(r'[0-9]{4,8}', pin): return self.out(400, '{}', 'application/json')
            with lock:
                if done.is_set(): return self.out(409, '{}', 'application/json')     # somebody else was first
                sc.pin_set(pin); tok = sc.new_session(); sc.lan_save(); done.set()
            self.out(200, '{"ok":true}', 'application/json', (('Set-Cookie', 'sc_lan=%s; Max-Age=31536000; Path=/; HttpOnly; SameSite=Strict' % tok),))
            if re.fullmatch(r'[A-Za-z]+(?:/[A-Za-z0-9_+\-]+){0,2}', tz):
                try:
                    with open(os.path.join(os.path.expanduser('~'), 'timezone'), 'w') as f: f.write(tz + '\n')
                except OSError: pass

    srv = sc.Door(('0.0.0.0', PORT), H); srv.daemon_threads = True
    print('No PIN yet: open http://%s:%d on a phone or PC and choose one.' % (sc.local_ip(), PORT), flush=True)
    def stop():
        while not done.wait(5):
            sc.lan_read()               # chosen in the terminal or in scan-control.txt meanwhile
            if sc._lan['pin']: break
        time.sleep(1); srv.shutdown()
    threading.Thread(target=stop, daemon=True).start(); srv.serve_forever(0.3); srv.server_close()


def network(sec=40):
    """after a power cut Wi-Fi comes up later than this program: wait a moment, so it gets the newest screens at once"""
    end = time.monotonic() + sec
    while time.monotonic() < end:
        try: socket.getaddrinfo('raw.githubusercontent.com', 443); return
        except OSError: time.sleep(1)


if __name__ == '__main__':
    spec = importlib.util.spec_from_file_location('scan_control', PROG); sc = importlib.util.module_from_spec(spec); spec.loader.exec_module(sc)
    os.makedirs(sc.CACHE, exist_ok=True); sc.lan_read()
    if not sc._lan['pin']: welcome(sc)
    network()
    server()
