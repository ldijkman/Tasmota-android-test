"""A pretend Tuya cloud for testing Tuya.java on a PC. The encryption + signature check use Tuya's own Python library:
   pip install tuya-device-sharing-sdk ; python3 fake_tuya.py [folder with live.m3u8]   (port 8099)"""
import hashlib, json, os, sys, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tuya_sharing import customerapi as T
DIR = sys.argv[1] if len(sys.argv) > 1 else '.'
S = {'acc': 'ACC1', 'ref': 'REF1/x+', 'polls': 0, 'renewed': 0, 'gone': 0, 'hls': 0}
LAMP = {'id': 'bflamp00000000000001', 'name': 'LSC smart GU10', 'online': True, 'category': 'dj', 'product_name': 'LSC smart GU10', 'sub': False, 'local_key': 'k3y#0123456789ab', 'status': []}
PLUG = {'id': 'bfplug00000000000001', 'name': 'LSC Power Plug', 'online': True, 'category': 'cz', 'product_name': 'Smart Plug', 'sub': False, 'local_key': 'k3y#0123456789ab', 'ip': '1.2.3.4', 'status': []}   # the plug itself: fake_plug.py
CAMS = [{'id': 'bf1234567890abcdefgh', 'name': 'LSC Indoor Mini', 'category': 'sp', 'online': True},
        {'id': 'bfnohls0000000000002', 'name': 'Old <b>cam</b>', 'category': 'sp', 'online': False}]
class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def send(self, b, t='application/json', code=200):
        b = b if isinstance(b, bytes) else json.dumps(b).encode()
        self.send_response(code); self.send_header('Content-Type', t); self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)
    def do_POST(self): self.go(self.rfile.read(int(self.headers.get('Content-Length') or 0)))
    def do_GET(self): self.go(b'')
    def go(self, raw):
        u = urllib.parse.urlparse(self.path); q = dict(urllib.parse.parse_qsl(u.query)); p = urllib.parse.unquote(u.path); now = int(time.time() * 1000)
        if p == '/state': return self.send(S)
        if p == '/use': global DIR; DIR = q['d']; S['hls'] = 0; S.pop('t0', None); return self.send(S)      # another video, same login
        if p.startswith('/v/') and p.endswith('live.m3u8') and os.path.exists(os.path.join(DIR, 'LIVE')):   # like the real LSC camera: a live list, 3 s pieces, AES-128
            n = int(open(os.path.join(DIR, 'LIVE')).read()); S['hls'] += 1; S.setdefault('t0', time.time()); t = open(os.path.join(DIR, 'live.m3u8')).read()
            seg = [x for x in t.split('\n') if x.endswith('.ts')]; key = [x for x in t.split('\n') if x.startswith('#EXT-X-KEY')]; now = int((time.time() - S['t0']) / 3)
            if now < 1: return self.send(b'wait', 'text/plain', 404)
            a, b = max(0, now - n), min(now, len(seg)); return self.send(('#EXTM3U\n#EXT-X-VERSION:3\n#EXT-X-TARGETDURATION:3\n#EXT-X-MEDIA-SEQUENCE:%d\n' % a + (key[0] + '\n' if key else '') + ''.join('#EXTINF:3.000,\n' + x + '\n' for x in seg[a:b])).encode(), 'application/x-mpegURL')
        if p.startswith('/v/') and os.path.exists(os.path.join(DIR, 'LIVE')): return self.send(open(os.path.join(DIR, os.path.basename(p)), 'rb').read(), 'video/mp2ts')
        if p.startswith('/v/'):
            f = os.path.join(DIR, os.path.basename(p)); S['hls'] += 1
            if S['hls'] < 3: return self.send(b'wait', 'text/plain', 404)          # the camera needs a moment
            return self.send(open(f, 'rb').read(), 'application/vnd.apple.mpegurl' if f.endswith('m3u8') else 'video/mp2t')
        if p == '/v1.0/m/life/home-assistant/qrcode/tokens':
            if q.get('usercode') != 'AbC123' or not q.get('clientid') or q.get('schema') != 'haauthorize': return self.send({'success': False, 'code': 'E1', 'msg': 'user code is wrong', 't': now})
            S['polls'] = 0; return self.send({'success': True, 'result': {'qrcode': 'QRTOKEN42'}, 't': now})
        if p.startswith('/v1.0/m/life/home-assistant/qrcode/tokens/'):
            S['polls'] += 1
            if p.endswith('QRTOKEN42') and S['polls'] >= 3:
                return self.send({'success': True, 't': now, 'result': {'access_token': S['acc'], 'refresh_token': S['ref'], 'expire_time': 58, 'uid': 'u1', 'terminal_id': 'term1', 'endpoint': 'http://127.0.0.1:8099', 'username': 'x'}})
            return self.send({'success': False, 'code': 'E2', 'msg': 'not scanned', 't': now})
        h = self.headers; rid = h['X-requestId']; key = hashlib.md5((rid + S['ref']).encode()).hexdigest(); sec = T._secret_generating(rid, '', key)
        body = json.loads(raw) if raw else {}
        want = T._restful_sign(key, q.get('encdata', ''), body.get('encdata', ''), {k: h.get(k, '') for k in ('X-appKey', 'X-requestId', 'X-sid', 'X-time', 'X-token')})
        if h['X-sign'] != want or h['X-token'] != S['acc']: return self.send({'success': False, 'code': 1004, 'msg': 'sign invalid', 't': now})
        dec = lambda e: json.loads(T._aex_gcm_decrypt(e, sec)) if e else {}
        a = dec(q.get('encdata')) or dec(body.get('encdata')); ok = lambda r: self.send({'success': True, 't': now, 'result': T._aes_gcm_encrypt(json.dumps(r), sec).decode()})
        if p == '/v1.0/m/token/' + S['ref']:
            S.update(acc='ACC2', ref='REF2', renewed=S['renewed'] + 1); r = {'expireTime': 7200, 'uid': 'u1', 'accessToken': 'ACC2', 'refreshToken': 'REF2'}
            S_old = sec; return ok(r)
        if p == '/v1.0/m/life/users/homes': return ok([{'ownerId': 77, 'name': 'Home'}])
        if p == '/v1.0/m/life/ha/home/devices' and a.get('homeId') == '77': return ok(CAMS + [PLUG, LAMP])
        if p == '/v1.0/m/life/devices/' + LAMP['id'] + '/status': return ok({'productKey': 'y', 'dpStatusRelationDTOS': [dict(dpId=i, statusCode=c, supportLocal=True, valueConvert='default', valueDesc='{}', valueType='x', statusFormat='{}', enumMappingMap={}) for i, c in ((20, 'switch_led'), (21, 'work_mode'), (22, 'bright_value_v2'), (23, 'temp_value_v2'), (24, 'colour_data_v2'), (26, 'countdown_1'), (31, 'sleep_mode'), (32, 'wakeup_mode'))]})
        if p == '/v1.0/m/life/devices/' + PLUG['id'] + '/status': return ok({'productKey': 'x', 'dpStatusRelationDTOS': [dict(dpId=i, statusCode=c, supportLocal=True, valueConvert='default', valueDesc=json.dumps(v), valueType='x', statusFormat='{}', enumMappingMap={}) for i, c, v in ((1, 'switch_1', {}), (9, 'countdown_1', {'unit': 's', 'scale': 0}), (18, 'cur_current', {'unit': 'mA', 'scale': 0}), (19, 'cur_power', {'unit': 'W', 'scale': 1}), (20, 'cur_voltage', {'unit': 'V', 'scale': 1}), (42, 'cycle_time', {'maxlen': 255}), (44, 'switch_inching', {'maxlen': 255}))]})
        if p.endswith('/stream/actions/allocate'):
            if a.get('type') == 'hls': S.pop('t0', None); S['asked'] = S.get('asked', 0) + 1
            if a.get('type') == 'hls' and 'nohls' not in p: return ok({'url': 'http://127.0.0.1:8099/v/live.m3u8?secret=abc'})
            if a.get('type') == 'rtsp': return ok({'url': 'rtsps://127.0.0.1:443/v1/secret'})
            return self.send({'success': False, 'code': 2008, 'msg': 'command or value not support', 't': now})
        if p == '/v1.0/m/token/terminal/expire' and a.get('terminalId') == 'term1': S['gone'] += 1; return ok(True)
        self.send({'success': False, 'code': 1108, 'msg': 'uri path invalid ' + p, 't': now})
ThreadingHTTPServer(('127.0.0.1', 8099), H).serve_forever()
