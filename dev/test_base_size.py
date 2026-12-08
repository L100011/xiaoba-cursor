# -*- coding: utf-8 -*-
"""测 CursorBaseSize 是否真的改变系统载入的指针尺寸"""
import ctypes
import time
import winreg
from ctypes import wintypes

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32
SPI_SETCURSORS = 0x0057
KEY = r'Control Panel\Cursors'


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


def probe():
    ci = CURSORINFO()
    ci.cbSize = ctypes.sizeof(CURSORINFO)
    if not user32.GetCursorInfo(ctypes.byref(ci)) or not ci.hCursor:
        return None
    ii = ICONINFO()
    if not user32.GetIconInfo(ci.hCursor, ctypes.byref(ii)):
        return None
    bm = BITMAP()
    ok = gdi32.GetObjectW(wintypes.HANDLE(ii.hbmColor), ctypes.sizeof(BITMAP), ctypes.byref(bm))
    return (bm.bmWidth, bm.bmHeight) if ok else None


def set_base(px):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, KEY, 0, winreg.KEY_SET_VALUE) as k:
        winreg.SetValueEx(k, 'CursorBaseSize', 0, winreg.REG_DWORD, int(px))
    user32.SystemParametersInfoW(SPI_SETCURSORS, 0, None, 3)


try:
    orig = winreg.QueryValueEx(winreg.OpenKey(winreg.HKEY_CURRENT_USER, KEY), 'CursorBaseSize')[0]
except OSError:
    orig = 32
print('原始 CursorBaseSize =', orig, ' 当前载入 =', probe())
for px in (48, 64, 96, 128, 200):
    set_base(px)
    time.sleep(0.5)
    print('CursorBaseSize=%3d -> 载入 %s' % (px, probe()))
set_base(orig)
time.sleep(0.3)
print('还原', orig, '->', probe())