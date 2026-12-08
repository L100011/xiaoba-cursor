# -*- coding: utf-8 -*-
"""小八指针 · 本地联动服务
网页里的「指针大小」滑杆通过它同步到 Windows 系统指针大小。
运行后监听 http://127.0.0.1:8791
  GET /ping            -> {"ok":true,"size":32}
  GET /size?px=96      -> 设置系统指针基准尺寸
"""
import base64
import ctypes
import io
import json
import os
import time
import winreg
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

HERE = os.path.dirname(os.path.abspath(__file__))
CUR_DIR = os.path.join(HERE, 'cursors')

ROLES = [
    ('arrow', 'Arrow'), ('help', 'Help'), ('appstart', 'AppStarting'),
    ('wait', 'Wait'), ('cross', 'Crosshair'), ('ibeam', 'IBeam'),
    ('nwse', 'NWPen'), ('no', 'No'), ('ns', 'SizeNS'), ('we', 'SizeWE'),
    ('nwse', 'SizeNWSE'), ('nesw', 'SizeNESW'), ('all', 'SizeAll'),
    ('up', 'UpArrow'), ('hand', 'Hand'), ('person', 'Person'), ('pin', 'Pin'),
]
FILES = {
    'arrow': 'xiaoba_arrow.ani', 'help': 'xiaoba_help.ani',
    'appstart': 'xiaoba_appstart.ani', 'wait': 'xiaoba_wait.ani',
    'cross': 'xiaoba_cross.ani', 'ibeam': 'xiaoba_ibeam.ani',
    'pen': 'xiaoba_pen.ani', 'no': 'xiaoba_no.ani', 'ns': 'xiaoba_ns.ani',
    'we': 'xiaoba_we.ani', 'nwse': 'xiaoba_nwse.ani', 'nesw': 'xiaoba_nesw.ani',
    'all': 'xiaoba_all.ani', 'up': 'xiaoba_up.ani', 'hand': 'xiaoba_hand.ani',
    'person': 'xiaoba_person.ani', 'pin': 'xiaoba_pin.ani',
}


def install_cursors(size=None):
    """把 cursors 目录里的文件写成当前方案并让它生效

    重点：每次尺寸都落到**不同文件名**（xiaoba_arrow_144.ani）。
    Windows 会按路径缓存已加载的光标，同名文件被覆盖时经常不重新读取，
    表现就是"滑杆拖了桌面不变"。换名字 = 强制重新加载。
    """
    size = int(size or read_size())
    paths = {}
    for key, name in FILES.items():
        paths[key] = os.path.join(CUR_DIR, name.replace('.ani', '_%d.ani' % size))
    reg = {}
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, '', 0, winreg.REG_SZ, '小八指针')
        for key in CURSOR_KEYS:
            src = key.lower()
            src = {'nwpen': 'pen', 'crosshair': 'cross', 'uparrow': 'up',
                   'appstarting': 'appstart'}.get(src, src)
            if src.startswith('size'):
                src = src[4:]
            reg[key] = paths[src]
            winreg.SetValueEx(k, key, 0, winreg.REG_SZ, paths[src])
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,
                            KEY + r'\Schemes\小八指针', 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, '', 0, winreg.REG_SZ,
                          ','.join(paths[s] for s in
                                   ('arrow', 'help', 'appstart', 'wait', 'cross', 'ibeam',
                                    'pen', 'no', 'ns', 'we', 'nwse', 'nesw', 'all',
                                    'up', 'hand', 'person', 'pin')))
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSOR_SIZE, size, None, 3)
    hard_reload(reg)
    return len(paths)


CURSOR_KEYS = ('Arrow', 'Help', 'AppStarting', 'Wait', 'Crosshair', 'IBeam',
               'NWPen', 'No', 'SizeNS', 'SizeWE', 'SizeNWSE', 'SizeNESW',
               'SizeAll', 'UpArrow', 'Hand', 'Person', 'Pin')
DEFAULT_CUR = {'Arrow': 'aero_arrow.cur', 'Help': 'aero_helpsel.cur',
               'AppStarting': 'aero_working.ani', 'Wait': 'aero_busy.ani',
               'Crosshair': 'aero_cross.cur', 'IBeam': 'aero_text.cur',
               'NWPen': 'aero_pen.cur', 'No': 'aero_unavail.cur',
               'SizeNS': 'aero_ns.cur', 'SizeWE': 'aero_ew.cur',
               'SizeNWSE': 'aero_nwse.cur', 'SizeNESW': 'aero_nesw.cur',
               'SizeAll': 'aero_move.cur', 'UpArrow': 'aero_up.cur',
               'Hand': 'aero_link.cur', 'Person': 'aero_person.cur',
               'Pin': 'aero_pin.cur'}


def _write_cursor_values(mapping):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        for key in CURSOR_KEYS:
            if key in mapping:
                winreg.SetValueEx(k, key, 0, winreg.REG_SZ, mapping[key])


def hard_reload(paths):
    """硬重载：先切到系统默认箭头，再切回小八。

    只用 SPI_SETCURSORS 时 Windows 有时会拿内存里已加载的旧光标，
    切一次默认方案能保证它把文件重新读一遍。
    """
    win = os.environ.get('SystemRoot', r'C:\Windows')
    default = {k: os.path.join(win, 'cursors', v) for k, v in DEFAULT_CUR.items()}
    try:
        _write_cursor_values(default)
        ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
        time.sleep(0.08)
    finally:
        _write_cursor_values(paths)
        ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
        try:
            res = ctypes.c_ulong()
            ctypes.windll.user32.SendMessageTimeoutW(
                0xFFFF, 0x001A, 0, 'Control Panel\\Cursors', 0x0002, 1000,
                ctypes.byref(res))
        except Exception:                       # noqa: BLE001
            pass


def publish(size):
    """把刚生成的文件按尺寸另存一份，并清掉过期的尺寸副本"""
    for key, name in FILES.items():
        src = os.path.join(CUR_DIR, name)
        dst = os.path.join(CUR_DIR, name.replace('.ani', '_%d.ani' % size))
        if os.path.abspath(src) != os.path.abspath(dst) and os.path.isfile(src):
            import shutil
            shutil.copyfile(src, dst)
    keep = '_%d.ani' % size
    for f in os.listdir(CUR_DIR):
        if f.startswith('xiaoba_') and f.endswith('.ani') and '_' in f:
            if f.rstrip('.ani').split('_')[-1].isdigit() and not f.endswith(keep):
                try:
                    os.remove(os.path.join(CUR_DIR, f))
                except OSError:
                    pass


def build_from_png(png_path):
    import importlib
    import sys
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import cursor_build
    importlib.reload(cursor_build)
    return cursor_build.build(png_path)


def save_data_url(data_url):
    head, _, b64 = data_url.partition(',')
    raw = base64.b64decode(b64)
    ext = 'png'
    if 'gif' in head:
        ext = 'gif'
    p = os.path.join(HERE, 'assets', 'custom_%d.%s' % (int(time.time()), ext))
    os.makedirs(os.path.dirname(p), exist_ok=True)
    open(p, 'wb').write(raw)
    if ext == 'gif':
        from PIL import Image
        im = Image.open(io.BytesIO(raw))
        im.seek(0)
        png = p[:-4] + '.png'
        im.convert('RGBA').save(png)
        return png
    return p

KEY = r'Control Panel\Cursors'
SPI_SETCURSORS = 0x0057
SPI_SETCURSOR_SIZE = 0x2029          # Windows 10/11 内部光标缩放
MIN_PX, MAX_PX = 24, 160


STATE = os.path.join(HERE, 'state.json')

import threading
_REBUILD_LOCK = threading.Lock()


def load_state():
    try:
        return json.load(open(STATE, 'r', encoding='utf-8'))
    except Exception:                                    # noqa: BLE001
        return {'sprite': os.path.join(HERE, 'assets', 'zhizhen2.png'), 'size': read_size()}


def save_state(png=None, size=None, speed=None):
    st = load_state()
    if png:
        st['sprite'] = png
    if size:
        st['size'] = int(size)
    if speed:
        st['speed'] = float(speed)
    json.dump(st, open(STATE, 'w', encoding='utf-8'), ensure_ascii=False)
    return st


STEPS = (32, 40, 48, 56, 64, 72, 80, 88, 96, 112, 128, 144, 160)


def snap(px):
    """系统只认这些档位；取最近档，界面数字就等于桌面实际像素"""
    px = int(px)
    return min(STEPS, key=lambda s: abs(s - px))


def rebuild(size=None, sprite=None):
    global _REBUILD_LOCK
    with _REBUILD_LOCK:
        return _rebuild(size, sprite)


def _rebuild(size=None, sprite=None):
    st = load_state()
    if size:
        st = save_state(size=snap(size))
    if sprite:
        st = save_state(png=sprite)
    import importlib
    import sys
    if HERE not in sys.path:
        sys.path.insert(0, HERE)
    import cursor_set
    importlib.reload(cursor_set)
    main = st['sprite']
    alt = os.path.join(HERE, 'assets', 'xiaoba_open.png')
    if os.path.basename(main) != 'xiaoba.png':
        alt = main                       # 自定义图案：所有状态都用它
    built = cursor_set.build(main, alt, size=st.get('size') or 96,
                             speed=st.get('speed') or 1.0)
    publish(st.get('size') or 96)
    install_cursors(st.get('size') or 96)
    apply_size(st.get('size') or 96)
    return {'ok': True, 'built': len(built), 'size': st.get('size'),
            'speed': st.get('speed') or 1.0,
            'sprite': os.path.basename(st['sprite'])}


def read_size():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY) as k:
            return winreg.QueryValueEx(k, 'CursorBaseSize')[0]
    except OSError:
        return 32


def apply_size(px):
    px = max(MIN_PX, min(MAX_PX, int(px)))
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, 'CursorBaseSize', 0, winreg.REG_DWORD, px)
    # 先尝试内部缩放接口，再刷新光标
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSOR_SIZE, px, None, 3)
    ctypes.windll.user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
    return px


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'

    def _send(self, obj, code=200):
        body = json.dumps(obj, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', 'application/json; charset=utf-8')
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Cache-Control', 'no-store')
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header('Access-Control-Allow-Origin', '*')
        self.send_header('Access-Control-Allow-Headers', '*')
        self.send_header('Access-Control-Allow-Methods', 'GET, POST, OPTIONS')
        self.send_header('Access-Control-Allow-Private-Network', 'true')
        self.send_header('Content-Length', '0')
        self.end_headers()

    def do_POST(self):
        u = urlparse(self.path)
        try:
            n = int(self.headers.get('Content-Length') or 0)
            data = json.loads(self.rfile.read(n) or b'{}')
            if u.path == '/apply':
                src = data.get('png') or ''
                if src.startswith('data:'):
                    png = save_data_url(src)
                elif src.startswith('http'):
                    import urllib.request
                    png = os.path.join(HERE, 'assets', 'custom_%d.png' % int(time.time()))
                    os.makedirs(os.path.dirname(png), exist_ok=True)
                    urllib.request.urlretrieve(src, png)
                else:
                    rel = data.get('file') or ''
                    p = os.path.normpath(os.path.join(HERE, rel))
                    if rel and p.startswith(HERE) and os.path.isfile(p):
                        png = p
                    else:
                        return self._send({'ok': False, 'error': 'no image'}, 400)
                save_state(png=png)
                self._send(rebuild())
            elif u.path == '/reset':
                save_state(png=os.path.join(HERE, 'assets', 'xiaoba.png'))
                r = rebuild()
                r['reset'] = True
                self._send(r)
            else:
                self._send({'ok': False, 'error': 'unknown'}, 404)
        except Exception as e:                       # noqa: BLE001
            self._send({'ok': False, 'error': str(e)}, 500)

    def do_GET(self):
        u = urlparse(self.path)
        q = parse_qs(u.query)
        try:
            if u.path == '/ping':
                self._send({'ok': True, 'size': read_size(),
                            'speed': load_state().get('speed') or 1.0})
            elif u.path == '/state':
                st = load_state()
                self._send({'ok': True, 'size': st.get('size'), 'sprite': os.path.basename(st.get('sprite') or '')})
            elif u.path == '/refresh':
                n = install_cursors(read_size())
                self._send({'ok': True, 'size': read_size(), 'files': n})
            elif u.path == '/frame':
                role = (q.get('role', ['arrow'])[0] or 'arrow')
                role = ''.join(ch for ch in role if ch.isalnum())
                p = os.path.join(CUR_DIR, 'preview_%s.png' % role)
                if not os.path.isfile(p):
                    p = os.path.join(CUR_DIR, 'preview_arrow.png')
                raw = open(p, 'rb').read()
                self.send_response(200)
                self.send_header('Content-Type', 'image/png')
                self.send_header('Content-Length', str(len(raw)))
                self.send_header('Access-Control-Allow-Origin', '*')
                self.send_header('Cache-Control', 'no-store')
                self.end_headers()
                self.wfile.write(raw)
            elif u.path == '/speed':
                x = float(q.get('x', ['1.0'])[0])
                x = max(0.3, min(3.0, x))
                save_state(speed=x)
                self._send(rebuild())
            elif u.path == '/size':
                px = int(q.get('px', ['32'])[0])
                target = snap(px)
                st = load_state()
                f = os.path.join(CUR_DIR, 'xiaoba_arrow_%d.ani' % target)
                # 已经是这个尺寸且文件还在，就不重复重建
                if st.get('size') == target and os.path.isfile(f):
                    self._send({'ok': True, 'built': 17, 'size': target,
                                'sprite': os.path.basename(st.get('sprite') or ''), 'cached': True})
                else:
                    self._send(rebuild(size=px))
            else:
                self._send({'ok': False, 'error': 'unknown'}, 404)
        except Exception as e:                       # noqa: BLE001
            self._send({'ok': False, 'error': str(e)}, 500)

    def log_message(self, *a):
        pass


if __name__ == '__main__':
    # 启动即把当前尺寸写进系统，不需要打开任何页面
    try:
        install_cursors(read_size())
    except Exception:                            # noqa: BLE001
        pass
    apply_size(read_size())
    print('小八指针联动服务已启动 http://127.0.0.1:8791  当前尺寸', read_size())
    ThreadingHTTPServer(('127.0.0.1', 8791), Handler).serve_forever()