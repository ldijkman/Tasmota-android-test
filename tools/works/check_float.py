"""The ← button floats under the header on works.html, projects.html and manual.html, and never covers the place that a link jumps to.   python3 tools/works/check_float.py [folder]"""
import http.server, os, sys, threading
from functools import partial
from playwright.sync_api import sync_playwright
R = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))); O = sys.argv[1] if len(sys.argv) > 1 else ''; bad = 0
class Q(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
    def translate_path(self, p): return super().translate_path(p.replace('/Tasmota-android-test/', '/', 1))
v = http.server.ThreadingHTTPServer(('127.0.0.1', 8770), partial(Q, directory=R + '/site')); threading.Thread(target=v.serve_forever, daemon=True).start(); U = 'http://127.0.0.1:8770/'
def chk(t, c, x=''):
    global bad
    bad += not c; (not c or '-v' in sys.argv) and print('OK  ' if c else 'FAIL', t, '' if c else x, flush=True)
BOX = "(()=>{const b=[...document.querySelectorAll('.back')].filter(x=>x.offsetParent),r=b[0].getBoundingClientRect(),h=document.querySelector('header').getBoundingClientRect(),e=document.elementFromPoint(r.left+r.width/2,r.top+r.height/2);return {n:b.length,t:b[0].textContent,top:Math.round(r.top-h.bottom),bot:r.bottom,l:r.left,r:r.right,hit:e===b[0],H:r.height,w:document.documentElement.scrollWidth-innerWidth}})()"
PG = ['works.html#pi', 'works.html#linux', 'works.html#autostart', 'works.html#wheel', 'works.html#museum', 'works.html#tasmota', 'works.html#tplink', 'projects.html#tapo', 'projects.html#old-phone-cam', 'manual.html#rules', 'manual.html#card-ikea']
with sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get('CHROME', '/usr/bin/google-chrome'), args=['--no-sandbox']); n = 0
    for W, H, z, th in ((360, 740, 100, ''), (360, 740, 150, ''), (700, 800, 100, 'light'), (986, 590, 100, 'light'), (1280, 800, 100, ''), (1500, 900, 130, '')):
        x = b.new_context(viewport={'width': W, 'height': H}); x.add_init_script(f"try{{localStorage.site_zoom='{z}';localStorage.sc_theme='{th}'}}catch(e){{}}"); g = x.new_page(); er = []; g.on('pageerror', lambda e: er.append(str(e))); g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url else r.abort())
        for p in PG:
            g.goto('about:blank'); g.goto(U + p); g.wait_for_timeout(500); N = f'{W} {z}% {p}'; a = g.evaluate(BOX)
            for d in (900, 3000):
                g.evaluate(f"scrollTo(0,Math.min({d},document.querySelector('.back:not([hidden])') && [...document.querySelectorAll('.back')].find(x=>x.offsetParent).closest('section,.art').getBoundingClientRect().bottom+scrollY-innerHeight))"); g.wait_for_timeout(120); r = g.evaluate(BOX)
                chk(f'{N} floats at {d}', r['n'] == 1 and (abs(r['top'] - 8) <= 1 or g.evaluate('scrollY') < 90) and r['hit'] and r['l'] >= 0 and r['r'] <= W and r['H'] >= 44 * z / 100 and r['w'] <= a['w'], r)
            if O: g.evaluate('scrollTo(0,900)'); g.wait_for_timeout(150); g.screenshot(path=f"{O}/{W}-{z}-{p.replace('.html#','-')}.png")
            # every place on this page that a link jumps to: under the button, not behind it
            ids = g.evaluate("(()=>{const s=[...document.querySelectorAll('.back')].find(x=>x.offsetParent).closest('section,.art');return [...document.querySelectorAll('a[href*=\"#\"]')].map(a=>a.getAttribute('href').split('#')[1]).filter((i,k,A)=>i&&A.indexOf(i)===k&&/^[\\w-]+$/.test(i)&&document.getElementById(i)&&s.contains(document.getElementById(i))&&document.getElementById(i)!==s)})()")
            for i in ids:
                r = g.evaluate("i=>{const e=document.getElementById(i);for(let d=e.closest('details');d;d=d.parentElement.closest('details'))d.open=true;e.scrollIntoView();const t=e.getBoundingClientRect().top,b=[...document.querySelectorAll('.back')].find(x=>x.offsetParent).getBoundingClientRect().bottom;return [Math.round(t-b),scrollY+innerHeight>=document.documentElement.scrollHeight-2]}", i); n += 1
                chk(f'{N} jump to #{i}', 0 <= r[0] <= 70 or r[1] and r[0] > 0, r)
        g.goto('about:blank'); g.emulate_media(reduced_motion='reduce'); g.goto(U + 'works.html#linux'); g.wait_for_timeout(500); N = f'{W} {z}% search'; C = "[...document.querySelectorAll('#p-lin .lx,#p-lin .aun')].filter(e=>e.offsetParent).length"; al = g.evaluate(C); g.evaluate('scrollTo(0,2500)'); g.wait_for_timeout(100)
        for q, want in (('wifi', 'nmcli'), ('temperature', 'vcgencmd measure_temp'), ('Disk', 'df -h'), ('df -h', 'df -h /'), ('apt install', 'apt install'), ('imager', 'Imager'), ('lamp', 'curl')):
            g.fill('#lq', q); g.wait_for_timeout(80); c = g.evaluate(C); tx = g.inner_text('#p-lin'); r = g.evaluate("(()=>{const f=document.querySelector('#p-lin .lx:not(.nof),#p-lin .aun:not(.nof)'),e=[...document.querySelectorAll('#p-lin .lx,#p-lin .aun')].find(x=>x.offsetParent).getBoundingClientRect(),b=document.querySelector('.bbar').getBoundingClientRect();return [Math.round(e.top-b.bottom),scrollY,document.documentElement.scrollWidth-innerWidth]})()")
            chk(f'{N} {q}', 0 < c < al / 2 and want in tx and r[0] > 0 and r[0] < 300 * z / 100 and r[1] == 0 and r[2] <= 0 and str(c) in g.inner_text('#lqn'), (c, al, r, g.inner_text('#lqn'))); n += 1
            if O and q == 'Disk': g.screenshot(path=f'{O}/{W}-{z}-search.png')
        g.fill('#lq', 'sudo'); g.wait_for_timeout(80); c = g.evaluate(C); J = "(()=>{const f=document.querySelectorAll('#p-lin .now'),e=f[0].getBoundingClientRect(),b=document.querySelector('.bbar').getBoundingClientRect(),d=document.querySelector('#lqd').getBoundingClientRect();return [f.length,Math.round(e.top-b.bottom),e.top<innerHeight-60,d.right<=innerWidth&&d.width>40&&document.elementFromPoint(d.x+9,d.y+9).id==='lqd',document.documentElement.scrollWidth-innerWidth]})()"; wr = []
        for i in range(2, c + 1):
            g.click('#lqd'); g.wait_for_function("(()=>{const y=scrollY;return new Promise(r=>setTimeout(()=>r(scrollY===y),90))})()"); r = g.evaluate(J)
            if not (r[0] == 1 and r[1] > 0 and r[2] and r[3] and r[4] <= 0 and g.inner_text('#lqn').__eq__(f'{i} of {c}')): wr.append((i, r, g.inner_text('#lqn')))
            if O and i == 6: g.screenshot(path=f'{O}/{W}-{z}-next.png')
        chk(f'{N} next through all {c}', c > 20 and not wr, wr[:3]); g.click('#lqd'); a1 = g.inner_text('#lqn'); g.click('#lqp'); a2 = g.inner_text('#lqn'); g.press('#lq', 'Enter'); a3 = g.inner_text('#lqn'); g.press('#lq', 'Shift+Enter'); a4 = g.inner_text('#lqn'); chk(f'{N} round, previous, Enter', [a1[:4], a2[:5], a3[:4], a4[:5]] == ['1 of', f'{c} of', '1 of', f'{c} of'], (a1, a2, a3, a4)); g.fill('#lq', ''); g.wait_for_timeout(700); g.evaluate('scrollTo(0,2500)'); g.wait_for_timeout(100); g.evaluate("document.querySelector('#lq').blur()")
        g.fill('#lq', 'xyzzy'); chk(f'{N} nothing', g.evaluate(C) == 0 and 'Nothing found' in g.inner_text('#lqn')); g.click('#lqx'); g.wait_for_timeout(100); chk(f'{N} cleared, back at the same place', g.evaluate(C) == al and abs(g.evaluate('scrollY') - 2500) < 3, (g.evaluate(C), al, g.evaluate('scrollY')))
        g.fill('#lq', 'ssh'); g.evaluate("location.hash='linux-wifi'"); g.wait_for_timeout(300); chk(f'{N} a jump clears it', g.evaluate(C) == al and g.input_value('#lq') == ''); r = g.evaluate("(()=>{const a=document.querySelector('.bbar .back').getBoundingClientRect(),b=document.querySelector('.bbar .find').getBoundingClientRect();return [a.right<=b.left,a.height===b.height,b.right<=innerWidth,b.width]})()"); chk(f'{N} side by side', all(r[:3]) and r[3] > 120, r)
        chk(f'{W} no page errors', not er, er); x.close()
    b.close()
print(n, 'jumps checked,', bad, 'wrong'); sys.exit(bad > 0)
