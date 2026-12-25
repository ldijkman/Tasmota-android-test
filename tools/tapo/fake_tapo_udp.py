# Fake TP-Link devices that answer the UDP search question (port 20002), like python-kasa's _AesDiscoveryQuery sends it.
# Listens on 127.0.0.255 (= the "broadcast" of the test) and on each device's own address.
import binascii, json, socket, struct, select
from cryptography.hazmat.primitives import serialization
D = {'127.0.0.1': ('P110(EU)', 'SMART.TAPOPLUG', 'KLAP'), '127.0.0.2': ('P110(EU)', 'SMART.TAPOPLUG', 'AES'), '127.0.0.4': ('P110(EU)', 'SMART.TAPOPLUG', 'TPAP'),
     '127.0.0.7': ('L530E(EU)', 'SMART.TAPOBULB', 'TPAP'), '127.0.0.8': ('C200', 'SMART.IPCAMERA', 'AES'), '127.0.0.9': ('Archer', 'ROUTER', 'AES')}
def ok(q):
    ver, typ, op, size, flags, pad, ser, crc = struct.unpack('>BBHHBBII', q[:16])
    z = bytearray(q); z[12:16] = (0x5A6B7C8D).to_bytes(4, 'big')
    key = serialization.load_pem_public_key(json.loads(q[16:])['params']['rsa_key'].encode())
    good = (ver, typ, op, flags, pad) == (2, 0, 1, 17, 0) and size == len(q) - 16 and binascii.crc32(z) == crc and key.key_size == 2048
    if not good: print('BAD QUESTION', ver, typ, op, size, flags, pad, crc, key.key_size, flush=True)
    return good
S = {}
for ip in list(D) + ['127.0.0.255']:
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind((ip, 20002)); S[s] = ip
while True:
    for s in select.select(list(S), [], [])[0]:
        q, who = s.recvfrom(4096)
        if not ok(q): continue
        for t, ip in S.items():
            if ip in D and (S[s] == ip or S[s].endswith('.255')):
                m, ty, enc = D[ip]
                t.sendto(b'\x02\x00\x00\x01' + bytes(12) + json.dumps({'result': {'device_model': m, 'device_type': ty, 'ip': ip, 'mac': 'AA-BB', 'mgt_encrypt_schm': {'encrypt_type': enc, 'http_port': 80, 'is_support_https': False, 'lv': 2}}, 'error_code': 0}).encode(), who)
