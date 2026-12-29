import http.server,json,threading,subprocess,time
subprocess.run(['convert','-size','320x240','gradient:orange-navy','/tmp/f.jpg']); J=open('/tmp/f.jpg','rb').read()
def srv(port,f):
    class H(http.server.BaseHTTPRequestHandler):
        def do_GET(s):
            print(port,s.path,flush=True)
            try: f(s)
            except OSError: pass
        def log_message(s,*a): pass
    threading.Thread(target=http.server.ThreadingHTTPServer(('0.0.0.0',port),H).serve_forever,daemon=True).start()
def out(s,b,t): s.send_response(200); s.send_header('Content-Type',t); s.send_header('Content-Length',str(len(b))); s.end_headers(); s.wfile.write(b)
def cam(s):
    if s.path=='/status': return out(s,json.dumps({'name':'Camera Stream','camera':'Garden','version':'2.38'}).encode(),'application/json')
    if s.path.startswith('/snap'): return out(s,J,'image/jpeg')
    s.send_response(200); s.send_header('Content-Type','multipart/x-mixed-replace; boundary=B'); s.end_headers()
    while 1: s.wfile.write(b'--B\r\nContent-Type: image/jpeg\r\nContent-Length: %d\r\n\r\n'%len(J)+J+b'\r\n'); time.sleep(.3)
def house(s): out(s,json.dumps(dict(json.load(open('plafond-led-app/app/src/main/assets/house/manifest.json')),house={'id':'0123456789ab','kind':'pc','name':'dld-Think','net':'lan'})).encode() if s.path=='/manifest.json' else b'<title>PIN page</title><h1>PIN page of the house server</h1>','application/json' if s.path=='/manifest.json' else 'text/html')
srv(8080,cam); srv(8800,house); time.sleep(9999)
