# -*- coding: utf-8 -*-
"""从 Local Storage leveldb 里提取 data:image 字符串"""
import base64
import os
import re

D = r'C:\Users\Administrator\AppData\Local\Doubao\User Data\aha\users\ebe66d651948c8eedac484bf9d997353\profile_explorer\Local Storage\leveldb'
OUT = r'C:\Users\Administrator\Doubao\xiaoba-cursor\ls_found'
os.makedirs(OUT, exist_ok=True)

n = 0
for f in sorted(os.listdir(D)):
    p = os.path.join(D, f)
    if not os.path.isfile(p):
        continue
    raw = open(p, 'rb').read()
    for m in re.finditer(rb'data:image/[a-zA-Z0-9+.-]+;base64,[A-Za-z0-9+/=]{500,}', raw):
        s = m.group(0).decode('ascii')
        head, _, b64 = s.partition(',')
        ext = head.split('/')[1].split(';')[0]
        try:
            data = base64.b64decode(b64 + '=' * (-len(b64) % 4))
        except Exception:
            continue
        # 记录 key：向前找 60 字节可打印
        ctx = raw[max(0, m.start() - 80):m.start()]
        key = ''.join(chr(c) for c in ctx if 32 <= c < 127)
        out = os.path.join(OUT, '%02d_%d.%s' % (n, len(data), ext))
        open(out, 'wb').write(data)
        print('%-28s %9d B  key≈%s' % (os.path.basename(out), len(data), key[-60:]))
        n += 1
print('共', n)