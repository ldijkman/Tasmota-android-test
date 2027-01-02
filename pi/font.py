"""Makes the letters for the Pi's screen: Terminus Bold 12x24 from Debian, with the two half blocks that it lacks (for the logo and the QR code).
python3 pi/font.py Lat15-TerminusBold24x12.psf.gz OUT.psf.gz"""
import gzip, struct, sys
b = gzip.open(sys.argv[1]).read(); magic, ver, head, flags, n, size, h, w = struct.unpack('<8I', b[:32])
assert magic == 0x864ab572 and flags & 1 and (w, h) == (12, 24), (hex(magic), flags, w, h)
g = bytearray(b[head:head + n * size]); tab = b[head + n * size:].split(b'\xff')[:n]
chars = [[ord(c) for c in t.split(b'\xfe')[0].decode('utf-8')] for t in tab]
assert len(chars) == n
full = next(i for i, c in enumerate(chars) if 0x2588 in c); row = size // h
have = {x for c in chars for x in c}; todo = [x for x in (0x2580, 0x2584) if x not in have]
spare = [i for x in (0x2265, 0x2264, 0x2260, 0x03c0, 0x0162, 0x0163, 0x255e, 0x2561) for i, c in enumerate(chars) if c == [x] or (x in c and min(c) >= 0x100)]
spare = list(dict.fromkeys(spare)); assert len(spare) >= len(todo), 'no room'
for x in todo:
    i = spare.pop(0); print('glyph %d: %s becomes %s' % (i, ''.join(map(chr, chars[i])), chr(x)))
    ink, empty = g[full * size:full * size + row], bytes(row)
    g[i * size:(i + 1) * size] = b''.join(bytes(ink) if (y < h // 2) == (x == 0x2580) else empty for y in range(h)); tab[i] = chr(x).encode()
with open(sys.argv[2], 'wb') as f: f.write(gzip.compress(b[:head] + bytes(g) + b'\xff'.join(tab) + b'\xff', mtime=0))
