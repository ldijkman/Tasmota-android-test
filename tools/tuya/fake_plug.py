"""Pretend Tuya plugs on the LAN, made with tinytuya's own packing code: python3 fake_plug.py   (pip install tinytuya)
   127.0.0.31 = 3.1, .33 = 3.3, .34 = 3.4, .35 = 3.5, .22 = 3.3 that wants the list of values ("device22"); all with key 'k3y#0123456789ab'"""
import socket, threading, json, hmac, hashlib, os, sys, struct
from tinytuya.core import message_helper as M, header as H, command_types as CT
from tinytuya.core.crypto_helper import AESCipher
KEY = b'k3y#0123456789ab'; PORT = int(os.environ.get('PLUG_PORT', 6668)); LOG = []
def serve(c, ver, dev, st):
    v = float(ver) if ver != '22' else 3.3; key = KEY; hd = ('%.1f' % v).encode() + 12 * b'\0'; c.settimeout(20); buf = b''; nonce = None
    def out(seq, cmd, pl, code=0, head=False, ret=True):
        p = json.dumps(pl).encode() if isinstance(pl, dict) else pl
        if head: p = hd + p
        if v >= 3.5: return c.sendall(M.pack_message(M.TuyaMessage(seq, cmd, code if ret else None, p, 0, True, H.PREFIX_6699_VALUE, True), hmac_key=key))
        if v == 3.4: p = AESCipher(key).encrypt(p, False) if cmd != CT.SESS_KEY_NEG_RESP else AESCipher(key).encrypt(p, False, pad=False)
        elif v >= 3.2 and p:
            if head: p = hd + AESCipher(key).encrypt(p[15:], False)
            elif b'unvalid' not in p: p = AESCipher(key).encrypt(p, False)
            else: p = AESCipher(key).encrypt(p, False)
        if ret: p = struct.pack('>I', code) + p
        c.sendall(M.pack_message(M.TuyaMessage(seq, cmd, 0, p, 0, True, H.PREFIX_55AA_VALUE, None), hmac_key=key if v == 3.4 else None))
    try:
        while True:
            d = c.recv(4096)
            if not d: return
            buf += d
            while len(buf) >= 18:
                h = M.parse_header(buf)
                if (h.prefix == H.PREFIX_6699_VALUE) != (v >= 3.5): return           # wrong language: hang up
                if len(buf) < h.total_length: break
                m = M.unpack_message(buf[:h.total_length], hmac_key=key if v >= 3.4 else None, no_retcode=True); buf = buf[h.total_length:]
                if not m.crc_good: LOG.append('bad crc ' + ver); return
                p = m.payload
                if v == 3.4: p = AESCipher(key).decrypt(p, False, decode_text=False)
                elif v in (3.2, 3.3): p = AESCipher(key).decrypt(p[15:] if p.startswith(b'3.') else p, False, decode_text=False)
                elif p.startswith(b'3.1'):
                    assert hashlib.md5(b'data=' + p[19:] + b'||lpv=3.1||' + key).hexdigest()[8:24].encode() == p[3:19]; p = AESCipher(key).decrypt(p[19:], decode_text=False)
                if p.startswith(b'3.'): p = p[15:]
                if m.cmd == CT.SESS_KEY_NEG_START: mine, nonce = p, os.urandom(16); out(m.seqno, CT.SESS_KEY_NEG_RESP, nonce + hmac.new(key, mine, hashlib.sha256).digest()); continue
                if m.cmd == CT.SESS_KEY_NEG_FINISH:
                    assert p == hmac.new(key, nonce, hashlib.sha256).digest(); x = bytes(a ^ b for a, b in zip(mine, nonce))
                    key = AESCipher(KEY).encrypt(x, False, pad=False) if v == 3.4 else AESCipher(KEY).encrypt(x, use_base64=False, pad=False, iv=mine[:12])[12:28]; continue
                q = json.loads(p) if p else {}; LOG.append((ver, m.cmd, q)); print(ver, m.cmd, q, flush=True)
                if m.cmd in (CT.DP_QUERY, CT.DP_QUERY_NEW):
                    if ver == '22': out(m.seqno, m.cmd, b'json obj data unvalid'); continue
                    out(m.seqno, m.cmd, {'dps': {k: x for k, x in st.items() if k not in ('31', '32', '42')}}); continue      # like the real ones: these are not in the list
                if m.cmd == CT.UPDATEDPS and '19' not in st: out(m.seqno, m.cmd, b''); out(0, CT.STATUS, {'dps': {str(i): st[str(i)] for i in q.get('dpId', []) if str(i) in st}}, head=True, ret=False); continue
                if m.cmd == CT.UPDATEDPS: st['19'] += 7; out(m.seqno, m.cmd, b''); out(0, CT.STATUS, {'dps': dict({'19': st['19']}, **{str(i): st[str(i)] for i in q.get('dpId', []) if str(i) in st})}, head=v >= 3.2, ret=False); continue
                w = q.get('dps') or q.get('data', {}).get('dps', {})
                if ver == '22' and m.cmd == CT.CONTROL_NEW and all(x is None for x in w.values()): out(m.seqno, m.cmd, b''); out(0, CT.STATUS, {'dps': {k: st[k] for k in w if k in st}}, head=True, ret=False); continue
                if '31' in w and len(w['31']) and (len(__import__('base64').b64decode(w['31'])) - 2) % 12: out(m.seqno, m.cmd, b'', code=1); continue
                st.update(w); out(m.seqno, m.cmd, b''); s = {'dps': w} if v < 3.4 else {'protocol': 4, 't': 1, 'data': {'dps': w}}
                if v == 3.1: out(0, CT.STATUS, b'3.1' + b'0' * 16 + AESCipher(key).encrypt(json.dumps(s).encode()), ret=False)
                else: out(0, CT.STATUS, s, head=True, ret=False)
    except (socket.timeout, OSError): pass
    finally: c.close()
def plug(ip, ver):
    lamp = ver.endswith('L'); ver = ver.rstrip('L')      # 3.5L = a colour lamp; it refuses sleep_mode in the short form
    st = {'20': True, '21': 'colour', '22': 425, '23': 0, '24': '000703e803e8', '26': 0} if lamp else {'1': False, '9': 0, '18': 230, '19': 421, '20': 2312}; s = socket.socket(); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind((ip, PORT)); s.listen(4)
    while True: c, _ = s.accept(); threading.Thread(target=serve, args=(c, ver, 'dev' + ver, st), daemon=True).start()
if __name__ == '__main__':
    one = os.environ.get('PLUG_VER')
    if one: plug('0.0.0.0', one)
    for ip, ver in (('127.0.0.31', '3.1'), ('127.0.0.33', '3.3'), ('127.0.0.34', '3.4'), ('127.0.0.35', '3.5'), ('127.0.0.22', '22')): threading.Thread(target=plug, args=(ip, ver), daemon=True).start()
    threading.Event().wait()
