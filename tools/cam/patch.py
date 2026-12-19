# Patches rzeldent/esp32cam-rtsp for the Scan & Control camera flash page:
# 1. drop the brownout register write (it resets an ESP32-S3 by itself)
# 2. add Improv Wi-Fi over serial (tools/cam/improv.cpp), called first in loop()
import sys
src, inc = sys.argv[1], sys.argv[2]
s = open(src).read()
old = 'WRITE_PERI_REG(RTC_CNTL_BROWN_OUT_REG, 0);'
assert s.count(old) == 1, 'brownout line'
s = s.replace(old, '// brownout write removed: resets an ESP32-S3')
old = 'void loop()\n{\n  iotWebConf.doLoop();'
assert s.count(old) == 1, 'loop'
s = s.replace(old, 'void improv_loop();\nvoid loop()\n{\n  improv_loop();\n  iotWebConf.doLoop();')
s += '\n' + open(inc).read()
open(src, 'w').write(s)
print('patched')
