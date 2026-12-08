# -*- coding: utf-8 -*-
"""从 leveldb 原始块里找 data:image 图片，导出到 out 目录"""
import base64
import os
import re
import sys

ROOT = r'C:\Users\Administrator\Doubao\xiaoba-cursor\idb_doubao'
OUT = r'C:\Users\Administrator\Doubao\xiaoba-cursor\idb_found'
os.makedirs(OUT, exist_ok=True)

found = {}
for dirpath, _, files in os.walk(ROOT):
    for f in files:
        p = os.path.join(dirpath, f)
        raw = open(p, 'rb').read()
        # UTF-8 / ASCII
        for m in re.finditer(rb'data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=\\\\]{200,}', raw):
            s = m.group(0).decode('ascii')
            found.setdefault(hash(s), (s, p))
        # UTF-16LE
        try:
            txt = raw.decode('utf-16-le', 'ignore')
            for m in re.finditer(r'data:image/[a-zA-Z0-9.+-]+;base64,[A-Za-z0-9+/=\\]{200,}', txt):
                found.setdefault(hash(m.group(0)), (m.group(0), p))
        except Exception:
            pass

print('命中', len(found), '条')
for i, (h, (s, p)) in enumerate(sorted(found.items(), key=lambda kv: -len(kv[1][0]))):
    head, _, b64 = s.partition(',')
    ext = head.split('/')[1].split(';')[0]
    try:
        data = base64.b64decode(b64 + '=' * (-len(b64) % 4))
    except Exception as e:
        print('  decode fail', e)
        continue
    out = os.path.join(OUT, '%02d_%d.%s' % (i, len(data), ext))
    open(out, 'wb').write(data)
    print('  %-40s %8d bytes  <- %s' % (os.path.basename(out), len(data), os.path.basename(p)))