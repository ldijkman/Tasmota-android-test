import socket, struct, json, threading
S = {"onOff": 0, "brightness": 80, "color": {"r": 255, "g": 0, "b": 0}, "colorTemInKelvin": 0}
out = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
def scan():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM, socket.IPPROTO_UDP); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(('', 4001)); s.setsockopt(socket.IPPROTO_IP, socket.IP_ADD_MEMBERSHIP, struct.pack('4sl', socket.inet_aton('239.255.255.250'), socket.INADDR_ANY))
    while True:
        d, a = s.recvfrom(2048); m = json.loads(d)['msg']
        if m['cmd'] == 'scan':
            out.sendto(json.dumps({"msg": {"cmd": "scan", "data": {"ip": a[0], "device": "1F:80:C5:32:32:36:72:4E", "sku": "H6199", "wifiVersionSoft": "1.02.03"}}}).encode(), (a[0], 4002))
def cmd():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.bind(('', 4003))
    while True:
        d, a = s.recvfrom(2048); m = json.loads(d)['msg']; c = m['cmd']; v = m.get('data', {})
        if c == 'devStatus': out.sendto(json.dumps({"msg": {"cmd": "devStatus", "data": S}}).encode(), (a[0], 4002))
        elif c == 'turn': S['onOff'] = v['value']
        elif c == 'brightness': S['brightness'] = v['value']
        elif c == 'colorwc': S['color'] = v['color']; S['colorTemInKelvin'] = v['colorTemInKelvin']
threading.Thread(target=scan, daemon=True).start(); cmd()
