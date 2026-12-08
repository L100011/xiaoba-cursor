# -*- coding: utf-8 -*-
"""测量屏幕光标的实际像素尺寸：
把鼠标放到 A 点截一张、放到 B 点截一张，A 点附近的差异就是光标本体。
用 BitBlt + CAPTUREBLT 抓屏（CAPTUREBLT 才有机会带上光标层）。
"""
import ctypes
import sys
import time
from ctypes import wintypes

from PIL import Image

user32 = ctypes.windll.user32
gdi32 = ctypes.windll.gdi32

SRCCOPY = 0x00CC0020
CAPTUREBLT = 0x40000000
DIB_RGB_COLORS = 0
SM_CXSCREEN, SM_CYSCREEN = 0, 1


class BITMAPINFOHEADER(ctypes.Structure):
    _fields_ = [('biSize', wintypes.DWORD), ('biWidth', wintypes.LONG),
                ('biHeight', wintypes.LONG), ('biPlanes', wintypes.WORD),
                ('biBitCount', wintypes.WORD), ('biCompression', wintypes.DWORD),
                ('biSizeImage', wintypes.DWORD), ('biXPelsPerMeter', wintypes.LONG),
                ('biYPelsPerMeter', wintypes.LONG), ('biClrUsed', wintypes.DWORD),
                ('biClrImportant', wintypes.DWORD)]


class BITMAPINFO(ctypes.Structure):
    _fields_ = [('bmiHeader', BITMAPINFOHEADER), ('bmiColors', wintypes.DWORD * 3)]


def grab():
    w = user32.GetSystemMetrics(SM_CXSCREEN)
    h = user32.GetSystemMetrics(SM_CYSCREEN)
    hdc = user32.GetDC(0)
    mem = gdi32.CreateCompatibleDC(hdc)
    bmp = gdi32.CreateCompatibleBitmap(hdc, w, h)
    gdi32.SelectObject(mem, bmp)
    gdi32.BitBlt(mem, 0, 0, w, h, hdc, 0, 0, SRCCOPY | CAPTUREBLT)
    bi = BITMAPINFO()
    bi.bmiHeader.biSize = ctypes.sizeof(BITMAPINFOHEADER)
    bi.bmiHeader.biWidth = w
    bi.bmiHeader.biHeight = -h
    bi.bmiHeader.biPlanes = 1
    bi.bmiHeader.biBitCount = 32
    buf = ctypes.create_string_buffer(w * h * 4)
    gdi32.GetDIBits(mem, bmp, 0, h, buf, ctypes.byref(bi), DIB_RGB_COLORS)
    img = Image.frombuffer('RGBA', (w, h), buf, 'raw', 'BGRA', 0, 1).convert('RGB')
    gdi32.DeleteObject(bmp)
    gdi32.DeleteDC(mem)
    user32.ReleaseDC(0, hdc)
    return img


def probe(ax=300, ay=300, bx=1500, by=800, box=160):
    user32.SetCursorPos(ax, ay)
    time.sleep(0.35)
    a = grab()
    user32.SetCursorPos(bx, by)
    time.sleep(0.35)
    b = grab()
    pa = a.crop((ax - box, ay - box, ax + box, ay + box)).load()
    pb = b.crop((ax - box, ay - box, ax + box, ay + box)).load()
    minx = miny = 10 ** 9
    maxx = maxy = -1
    for y in range(box * 2):
        for x in range(box * 2):
            if pa[x, y] != pb[x, y]:
                minx = min(minx, x)
                maxx = max(maxx, x)
                miny = min(miny, y)
                maxy = max(maxy, y)
    if maxx < 0:
        return None
    return (maxx - minx + 1, maxy - miny + 1, minx - box, miny - box)


if __name__ == '__main__':
    r = probe()
    print('光标尺寸测量：', r)
    print('（None 表示抓屏拿不到光标层，此路不通）')