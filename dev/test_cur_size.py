# -*- coding: utf-8 -*-
"""验证 Win10 下 .cur 单尺寸条目是否按原尺寸显示"""
import ctypes
import os
import struct
import sys
import time
from ctypes import wintypes

from PIL import Image

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from cursor_build import cur_multi  # noqa

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
SPI_SETCURSORS = 0x0057


class ICONINFO(ctypes.Structure):
    _fields_ = [('fIcon', wintypes.BOOL), ('xHotspot', wintypes.DWORD),
                ('yHotspot', wintypes.DWORD), ('hbmMask', wintypes.HBITMAP),
                ('hbmColor', wintypes.HBITMAP)]


class CURSORINFO(ctypes.Structure):
    _fields_ = [('cbSize', wintypes.DWORD), ('flags', wintypes.DWORD),
                ('hCursor', wintypes.HANDLE), ('ptScreenPos', wintypes.POINT)]


class BITMAP(ctypes.Structure):
    _fields_ = [('bmType', ctypes.c_long), ('bmWidth', ctypes.c_long),
                ('bmHeight', ctypes.c_long), ('bmWidthBytes', ctypes.c_long),
                ('bmPlanes', ctypes.c_ushort), ('bmBitsPixel', ctypes.c_ushort),
                ('bmBits', ctypes.c_void_p)]


def probe_hcursor_size():
    ci = CURSORINFO()
    ci.cbSize = ctypes.sizeof(CURSORINFO)
    if not user32.GetCursorInfo(ctypes.byref(ci)):
        return None
    if not ci.hCursor:
        return None
    ii = ICONINFO()
    if not user32.GetIconInfo(ci.hCursor, ctypes.byref(ii)):
        return None
    bm = BITMAP()
    h = wintypes.HANDLE(ii.hbmColor)
    ok = gdi32.GetObjectW(h, ctypes.sizeof(BITMAP), ctypes.byref(bm))
    return (bm.bmWidth, bm.bmHeight) if ok else None


def make_test(size):
    im = Image.open(os.path.join(HERE, 'assets', 'zhizhen2.png')).convert('RGBA')
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    cv = Image.new('RGBA', (size, size), (0, 0, 0, 0))
    t = im.copy()
    t.thumbnail((size - 2, size - 2), Image.LANCZOS)
    cv.alpha_composite(t, ((size - t.width) // 2, (size - t.height) // 2))
    path = os.path.join(HERE, 'cursors', '_test_%d.cur' % size)
    open(path, 'wb').write(cur_multi([(cv, (size // 2, size // 2))]))
    return path


if __name__ == '__main__':
    import winreg
    KEY = r'Control Panel\Cursors'
    saved = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY), 'Arrow')[0]
    print('原本 Arrow =', saved)
    try:
        for size in (32, 96, 128):
            p = make_test(size)
            with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
                winreg.SetValueEx(k, 'Arrow', 0, winreg.REG_SZ, p)
            user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
            time.sleep(0.6)
            print('文件 %3dpx -> 系统载入尺寸 %s' % (size, probe_hcursor_size()))
    finally:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
            winreg.SetValueEx(k, 'Arrow', 0, winreg.REG_SZ, saved)
        user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)
        for f in os.listdir(os.path.join(HERE, 'cursors')):
            if f.startswith('_test_'):
                os.remove(os.path.join(HERE, 'cursors', f))
        print('已还原 Arrow =', saved)