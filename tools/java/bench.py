"""Starts Scenes.java + Rules.java (the phone's house server) on this PC, with the pretend devices of a Python test. Needs a JDK."""
import glob, json, os, subprocess, tempfile, threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
D = os.path.dirname(os.path.abspath(__file__)); APP = D + '/../../plafond-led-app/app/src/main/java/nl/dijkman/plafondled/'


def start(fakes):
    """fakes: {name: function(*args) -> text}. Returns ask(do, **values) -> answer"""
    class H(BaseHTTPRequestHandler):
        def log_message(self, *a): pass

        def do_POST(self):
            a = json.loads(self.rfile.read(int(self.headers['Content-Length'])))
            try: c, t = 200, fakes[self.path[1:]](*a)
            except Exception as e: c, t = 500, str(e)
            t = t.encode(); self.send_response(c); self.send_header('Content-Length', str(len(t))); self.end_headers(); self.wfile.write(t)
    s = ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=s.serve_forever, daemon=True).start()
    o = tempfile.mkdtemp(); w = open(APP + 'WizSched.java', encoding='utf-8').read(); cut = lambda a, b: w[w.index(a):w.index(b)]
    with open(o + '/WizSched.java', 'w', encoding='utf-8') as f:   # only the time and sun formulas of the real one
        f.write('package nl.dijkman.plafondled; import org.json.*; import java.util.*; final class WizSched { static final Map<String, Long> AUTO = new HashMap<>(); static void setAuto(android.content.Context c, String m, String ip, long e) { if (e > 0) AUTO.put(m, e); else AUTO.remove(m); }\n'
                + cut('    /** minute of the day for this slot', '    /** send; when the lamp') + cut('    /** sunrise and sunset in minutes', '    private WizSched()') + '}')
    subprocess.run(['javac', '-nowarn', '-encoding', 'UTF-8', '-d', o] + glob.glob(D + '/**/*.java', recursive=True) + [APP + 'Scenes.java', APP + 'Rules.java', o + '/WizSched.java'], check=True, stderr=subprocess.DEVNULL)
    p = subprocess.Popen(['java', '-cp', o, 'nl.dijkman.plafondled.SceneT', str(s.server_address[1])], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, encoding='utf-8', env={k: v for k, v in os.environ.items() if 'JAVA' not in k})

    def ask(do, **k):
        p.stdin.write(json.dumps(dict(k, do=do)) + '\n'); p.stdin.flush(); return json.loads(p.stdout.readline())
    return ask
