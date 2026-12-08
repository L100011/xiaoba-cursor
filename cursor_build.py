# -*- coding: utf-8 -*-
"""把任意一张透明 PNG 变成 Windows 全套 17 个指针（.cur / .ani）
用法：python cursor_build.py 图片路径
"""
import base64
import io
import os
import struct
import sys

from PIL import Image, ImageDraw

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cursors')
os.makedirs(OUT, exist_ok=True)

BROWN = (74, 59, 50, 255)
BLUE = (143, 193, 227, 255)
S = 512                      # 绘制画布
SIZES = (96, )
TARGET = 96                  # 兼容保留
CANVAS = 96                  # 写进 .ani/.cur 的画布边长（固定，避免被系统缩放抵掉）
CONTENT = 96                 # 内容在这张画布上占的像素（由滑杆决定，带下限）


# ---------------- 打包 ----------------
def image_data(img):
    w, h = img.size
    px = img.load()
    xor = bytearray()
    for y in range(h - 1, -1, -1):
        for x in range(w):
            r, g, b, a = px[x, y]
            xor += bytes((b, g, r, a))
    row = ((w + 31) // 32) * 4
    mask = bytearray()
    for y in range(h - 1, -1, -1):
        bits = bytearray(row)
        for x in range(w):
            if px[x, y][3] < 24:
                bits[x // 8] |= 0x80 >> (x % 8)
        mask += bits
    bih = struct.pack('<IiiHHIIiiII', 40, w, h * 2, 1, 32, 0, len(xor) + len(mask), 0, 0, 0, 0)
    return bih + bytes(xor) + bytes(mask)


def cur_multi(items):
    """items: [(image,(hx,hy)), ...]"""
    datas, entries, offset = [], [], 6 + 16 * len(items)
    for img, (hx, hy) in items:
        data = image_data(img)
        w, h = img.size
        entries.append(struct.pack('<BBBBHHII', w % 256, h % 256, 0, 0, hx, hy, len(data), offset))
        offset += len(data)
        datas.append(data)
    return struct.pack('<HHH', 0, 2, len(items)) + b''.join(entries) + b''.join(datas)


def chunk(tag, data):
    pad = b'\x00' if len(data) % 2 else b''
    return tag + struct.pack('<I', len(data)) + data + pad


def ani_bytes(frames, speed=1.0):
    """frames: [(image,(hx,hy)), ...] 每帧一个完整 cur

    speed：动画倍速。ani 的 rate 单位是 1/60 秒，默认 6（≈100ms/帧），
    倍速越高 rate 越小，Windows 播放就越快。
    """
    curs = [cur_multi([f]) for f in frames]
    n = len(curs)
    jiff = max(1, min(60, int(round(6 / max(0.1, float(speed or 1.0))))))
    anih = struct.pack('<IIIIIIIII', 36, n, n, 0, 0, 0, 0, jiff, 1)
    rate = struct.pack('<%dI' % n, *([jiff] * n))
    body = b''
    for c in curs:
        body += chunk(b'icon', c)
    fram = b'fram' + body
    lst = b'LIST' + struct.pack('<I', len(fram)) + fram
    payload = b'ACON' + chunk(b'anih', anih) + chunk(b'rate', rate) + lst
    return b'RIFF' + struct.pack('<I', len(payload)) + payload


# ---------------- 缩放 ----------------
def resize_pa(im, size):
    import numpy as np
    # 先快速降采样到 2 倍目标，再做预乘运算，numpy 处理的像素少一个数量级
    if im.width > size * 2:
        im = im.resize((size * 2, size * 2), Image.BOX)
    a = np.asarray(im).astype(np.float32)
    al = a[:, :, 3:4] / 255.0
    pre = np.concatenate([a[:, :, :3] * al, a[:, :, 3:4]], axis=2)
    p = Image.fromarray(pre.astype('uint8'), 'RGBA').resize((size, size), Image.BOX)
    b = np.asarray(p).astype(np.float32)
    al2 = np.clip(b[:, :, 3:4] / 255.0, 1e-4, 1)
    rgb = np.clip(b[:, :, :3] / al2, 0, 255)
    return Image.fromarray(np.concatenate([rgb, b[:, :, 3:4]], axis=2).astype('uint8'), 'RGBA')


def load_sprite(path):
    im = Image.open(path).convert('RGBA')
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    return im


def fit(sprite, box, canvas):
    """把 sprite 等比贴进 canvas 的 box 区域"""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    im = sprite.copy()
    im.thumbnail((w, h), Image.LANCZOS)
    canvas.alpha_composite(im, (x0 + (w - im.width) // 2, y0 + (h - im.height) // 2))


def canvas_new():
    return Image.new('RGBA', (S, S), (0, 0, 0, 0))


def draw_arc(cv, start):
    d = ImageDraw.Draw(cv)
    r = int(S * 0.46)
    c = S // 2
    d.arc([c - r, c - r, c + r, c + r], start, start + 270,
          fill=(94, 155, 196, 255), width=int(S * 0.055))


def draw_dots(cv, i):
    d = ImageDraw.Draw(cv)
    bw = int(S * 0.30)
    x0, y0 = int(S * 0.66), int(S * 0.60)
    d.rounded_rectangle([x0, y0, x0 + bw, y0 + int(S * 0.18)], radius=int(S * 0.09),
                        fill=(255, 251, 243, 255), outline=BROWN, width=int(S * 0.036))
    r = int(S * 0.033)
    for k, xo in enumerate((0.055, 0.145, 0.235)):
        cx = x0 + int(S * xo)
        cy = y0 + int(S * 0.09)
        on = (i % 3) == k
        rr = r if on else int(r * 0.75)
        d.ellipse([cx - rr, cy - rr, cx + rr, cy + rr],
                  fill=BROWN if on else (186, 174, 164, 255))


def _place(cv, box_px):
    """把一帧内容缩到 box_px 见方，居中贴进固定 CANVAS 画布，返回 (图, 左上偏移, 实际边长)"""
    px = max(6, min(CANVAS, int(round(box_px))))
    im = resize_pa(cv, px)
    out = Image.new('RGBA', (CANVAS, CANVAS), (0, 0, 0, 0))
    ox = (CANVAS - px) // 2
    out.alpha_composite(im, (ox, ox))
    return out, ox, px


def save_cur(name, cv, hot=(0.5, 0.5)):
    im, ox, px = _place(cv, CONTENT)
    hx = int(round(ox + hot[0] * (px - 1)))
    hy = int(round(ox + hot[1] * (px - 1)))
    open(os.path.join(OUT, name), 'wb').write(cur_multi([(im, (hx, hy))]))
    return name


def save_ani(name, frames, hot=(0.5, 0.5), scale=1.0, speed=1.0):
    items = []
    for cv in frames:
        im, ox, px = _place(cv, CONTENT * scale)
        items.append((im, (int(round(ox + hot[0] * (px - 1))),
                           int(round(ox + hot[1] * (px - 1))))))
    open(os.path.join(OUT, name), 'wb').write(ani_bytes(items, speed))
    return name


def build(sprite_path, size=None):
    global TARGET, SIZES
    if size:
        TARGET = max(16, min(256, int(size)))
    SIZES = (TARGET,)          # 只出一个尺寸，Windows 没有别的可选，显示必然等于该像素
    sp = load_sprite(sprite_path)
    made = []

    # 统一版式：整张图铺满画布，四周留一点边
    def full():
        cv = canvas_new()
        pad = int(S * 0.02)
        fit(sp, (pad, pad, S - pad, S - pad), cv)
        return cv

    base = full()
    for name in ('xiaoba_arrow.cur', 'xiaoba_help.cur', 'xiaoba_person.cur',
                 'xiaoba_hand.cur', 'xiaoba_up.cur', 'xiaoba_cross.cur',
                 'xiaoba_ibeam.cur', 'xiaoba_pen.cur', 'xiaoba_no.cur',
                 'xiaoba_ns.cur', 'xiaoba_we.cur', 'xiaoba_nwse.cur',
                 'xiaoba_nesw.cur', 'xiaoba_all.cur'):
        made.append(save_cur(name, base, (0.5, 0.10)))
    made.append(save_cur('xiaoba_pin.cur', base, (0.5, 0.85)))

    frames = []
    for i in range(8):
        cv = canvas_new()
        fit(sp, (int(S * 0.14), int(S * 0.14), int(S * 0.86), int(S * 0.86)), cv)
        draw_arc(cv, i * 45)
        frames.append(cv)
    made.append(save_ani('xiaoba_wait.ani', frames, (0.5, 0.5)))

    frames = []
    for i in range(6):
        cv = canvas_new()
        dy = [0, -6, -10, -6, 0, 4][i]
        fit(sp, (0, dy, int(S * 0.78), S - 60 + dy), cv)
        draw_dots(cv, i)
        frames.append(cv)
    made.append(save_ani('xiaoba_appstart.ani', frames, (0.5, 0.10)))

    return made


if __name__ == '__main__':
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(
        os.path.dirname(os.path.abspath(__file__)), 'assets', 'xiaoba.png')
    out = build(src)
    print('生成', len(out), '个：', ', '.join(out))