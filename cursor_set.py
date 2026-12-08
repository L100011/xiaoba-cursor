# -*- coding: utf-8 -*-
"""按参考视频重做的「小八动态指针」一套：
角色占主体 + 左上角实心三角箭头 / 两侧弧形调整箭头 / 四向移动箭头，
每个状态都是多帧 .ani 动画。
"""
import math
import os

from PIL import Image, ImageDraw, ImageFilter

import cursor_build as cb

S = 512
OUT = cb.OUT

RED = (238, 84, 60, 255)
RED_D = (168, 42, 30, 255)
BLUE = (78, 146, 216, 255)
BLUE_D = (40, 98, 162, 255)
YELLOW = (246, 198, 56, 255)
YELLOW_D = (176, 132, 20, 255)
INK = (74, 59, 50, 255)
WHITE = (255, 255, 255, 255)
SHADOW = (55, 55, 70, 52)


# ---------------- 基础绘制 ----------------
def new():
    return Image.new('RGBA', (S, S), (0, 0, 0, 0))


def char(sprite, box, tilt=0.0, dy=0, shadow=True):
    """角色：先裁掉素材自带的白边，再按宽度等比放进 box，底部对齐"""
    im = sprite.copy()
    bb = im.getbbox()
    if bb:
        im = im.crop(bb)
    w = box[2] - box[0]
    h = box[3] - box[1]
    # 注意：thumbnail 只缩不放，素材本身小的时候会一直偏小 —— 这里强制等比放大到框内
    k = min(w / im.width, h / im.height)
    im = im.resize((max(1, int(im.width * k)), max(1, int(im.height * k))), Image.LANCZOS)
    if tilt:
        im = im.rotate(tilt, expand=True, resample=Image.BICUBIC)
    cv = new()
    x = box[0] + (w - im.width) // 2
    y = box[3] - im.height + dy
    if shadow:
        # 阴影只在小画布上模糊再放大，比在 512 画布上做高斯快一个数量级
        sw = max(10, int(im.width * 0.66))
        sh = Image.new('RGBA', (160, 48), (0, 0, 0, 0))
        ImageDraw.Draw(sh).ellipse([0, 12, 160, 36], fill=SHADOW)
        sh = sh.filter(ImageFilter.GaussianBlur(6))
        sh = sh.resize((sw, max(6, int(48 * sw / 160))), Image.BILINEAR)
        cyy = min(S - 6, y + im.height - 6)
        cv.alpha_composite(sh, (x + im.width // 2 - sw // 2, cyy - sh.height // 2))
    cv.alpha_composite(im, (x, y))
    return cv


def pointer_arrow(cv, color, color_dark, tip=(22, 16), size=150, angle=0):
    """实心三角指针箭头：尖端在最外侧，带白色描边保证任何背景都看得清"""
    layer = new()
    d = ImageDraw.Draw(layer)
    x, y = tip
    p = [(x, y),
         (x + size, y + int(size * 0.40)),
         (x + int(size * 0.40), y + size)]
    d.polygon(p, fill=color)
    # 内部高光，做出厚度
    d.polygon([(x + 16, y + 22), (x + int(size * 0.78), y + int(size * 0.40)),
               (x + int(size * 0.40), y + int(size * 0.80))], fill=color_dark)
    # 白边
    d.line(p + [p[0]], fill=WHITE, width=11, joint='curve')
    d.line(p + [p[0]], fill=color_dark, width=4, joint='curve')
    if angle:
        layer = layer.rotate(angle, center=(x, y), resample=Image.BICUBIC)
    cv.alpha_composite(layer)


def side_arcs(cv, vertical, color, box=(150, 110, 370, 450), gap=26, w=22):
    """贴着角色的弧形调整箭头（黄色括号），不遮脸"""
    l, t, r, b = box
    d = ImageDraw.Draw(cv)
    if not vertical:
        cy = (t + b) // 2
        d.arc([l - gap - 64, t - 6, l - gap + 56, b + 6], 118, 242, fill=color, width=w)
        d.arc([r + gap - 56, t - 6, r + gap + 64, b + 6], -62, 62, fill=color, width=w)
        d.polygon([(l - gap - 60, cy), (l - gap - 12, cy - 40), (l - gap - 6, cy + 34)], fill=color)
        d.polygon([(r + gap + 60, cy), (r + gap + 12, cy - 40), (r + gap + 6, cy + 34)], fill=color)
    else:
        cx = (l + r) // 2
        d.arc([l - 6, t - gap - 64, r + 6, t - gap + 56], 208, 332, fill=color, width=w)
        d.arc([l - 6, b + gap - 56, r + 6, b + gap + 64], 28, 152, fill=color, width=w)
        d.polygon([(cx, t - gap - 60), (cx - 40, t - gap - 12), (cx + 34, t - gap - 6)], fill=color)
        d.polygon([(cx, b + gap + 60), (cx - 40, b + gap + 12), (cx + 34, b + gap + 6)], fill=color)


def diag_arcs(cv, k, color, box=(170, 130, 350, 430), gap=12, length=110, w=20):
    """两个对角箭头，从角色四角往外指，中间留给角色"""
    l, t, r, b = box
    d = ImageDraw.Draw(cv)
    for (px, py), (dx, dy) in (((l, t), (-k[0], -k[1])), ((r, b), (k[0], k[1]))):
        x1, y1 = px + dx * gap, py + dy * gap
        x2, y2 = x1 + dx * length, y1 + dy * length
        d.line([x1, y1, x2, y2], fill=color, width=w)
        d.polygon([(x2, y2),
                   (x2 - dx * 44 + dy * 30, y2 - dy * 44 - dx * 30),
                   (x2 - dx * 44 - dy * 30, y2 - dy * 44 + dx * 30)], fill=color)


def four_arrows(cv, color, box=(170, 130, 350, 430), gap=16, length=90, w=18):
    """四向移动箭头：从中心往四个方向伸出，中段被角色遮住"""
    l, t, r, b = box
    cx, cy = (l + r) // 2, (t + b) // 2
    d = ImageDraw.Draw(cv)
    ends = ((r + gap + length, cy, 1, 0), (l - gap - length, cy, -1, 0),
            (cx, b + gap + length, 0, 1), (cx, t - gap - length, 0, -1))
    for x2, y2, dx, dy in ends:
        d.line([cx, cy, x2, y2], fill=color, width=w)
        d.polygon([(x2, y2),
                   (x2 - dx * 44 + dy * 28, y2 - dy * 44 - dx * 28),
                   (x2 - dx * 44 - dy * 28, y2 - dy * 44 + dx * 28)], fill=color)


def badge(cv, text, color, at, r=60):
    d = ImageDraw.Draw(cv)
    d.ellipse([at[0] - r, at[1] - r, at[0] + r, at[1] + r], fill=WHITE,
              outline=color, width=11)
    if text:
        f = _font(int(r * 1.2))
        bb = d.textbbox((0, 0), text, font=f)
        d.text((at[0] - (bb[2] - bb[0]) / 2 - bb[0], at[1] - (bb[3] - bb[1]) / 2 - bb[1]),
               text, font=f, fill=color)


def _font(px):
    from PIL import ImageFont
    for p in (r'C:\Windows\Fonts\msyhbd.ttc', r'C:\Windows\Fonts\segoeuib.ttf'):
        try:
            return ImageFont.truetype(p, px)
        except Exception:                       # noqa: BLE001
            continue
    return ImageFont.load_default()


def pencil(cv, angle=-34, dy=0):
    layer = new()
    d = ImageDraw.Draw(layer)
    x, y = 232, 236 + dy
    d.rounded_rectangle([x, y, x + 210, y + 50], radius=12, fill=YELLOW,
                        outline=YELLOW_D, width=6)
    d.polygon([(x + 210, y), (x + 282, y + 25), (x + 210, y + 50)],
              fill=(250, 232, 200, 255), outline=INK)
    d.polygon([(x + 260, y + 15), (x + 282, y + 25), (x + 260, y + 35)], fill=INK)
    layer = layer.rotate(angle, center=(x + 100, y + 25), resample=Image.BICUBIC)
    cv.alpha_composite(layer)


def cross_out(cv, at=(150, 132)):
    d = ImageDraw.Draw(cv)
    x, y = at
    for a, b in (((-1, -1), (1, 1)), ((1, -1), (-1, 1))):
        d.line([x + a[0] * 58, y + a[1] * 58, x + b[0] * 58, y + b[1] * 58],
               fill=WHITE, width=34)
        d.line([x + a[0] * 58, y + a[1] * 58, x + b[0] * 58, y + b[1] * 58],
               fill=RED, width=20)


def dots(cv, i):
    d = ImageDraw.Draw(cv)
    for k in range(3):
        on = (i % 3) == k
        r = 26 if on else 17
        cx, cy = 300 + k * 56, 96
        d.ellipse([cx - r, cy - r, cx + r, cy + r], outline=WHITE, width=6)
        d.ellipse([cx - r, cy - r, cx + r, cy + r],
                  fill=INK if on else (188, 178, 168, 255))


def ring(cv, start):
    d = ImageDraw.Draw(cv)
    r = int(S * 0.44)
    c = S // 2
    d.arc([c - r, c - r, c + r, c + r], start, start + 260, fill=WHITE, width=38)
    d.arc([c - r, c - r, c + r, c + r], start, start + 260, fill=BLUE, width=24)


# ---------------- 整套 ----------------
def build(sprite_main, sprite_alt=None, size=96, speed=1.0):
    cb.TARGET = max(16, min(256, int(size)))
    cb.SIZES = (cb.TARGET,)
    SPEED = max(0.1, float(speed or 1.0))
    sp = cb.load_sprite(sprite_main)
    alt = cb.load_sprite(sprite_alt) if sprite_alt and os.path.exists(sprite_alt) else sp
    big = (112, 96, 506, 512)           # 角色主体框（几乎占满画布，滑杆数字≈屏幕上看到的大小）
    made = []

    def bob(i, amp=9, n=3):
        return int(-amp * math.sin(math.pi * (i % n) / max(1, n - 1)))

    def normalize(frames, ratio=0.97):
        """把整帧内容对齐到画布中心，并返回该缩放到画布 ratio 的系数

        注意：这里**不做重采样**，缩放留到最终尺寸一次完成，
        少一次 512 画布的 resize，整批生成快 0.5 秒左右。
        """
        boxes = [f.getbbox() for f in frames if f.getbbox()]
        if not boxes:
            return frames, 1.0
        x0 = min(b[0] for b in boxes); y0 = min(b[1] for b in boxes)
        x1 = max(b[2] for b in boxes); y1 = max(b[3] for b in boxes)
        cw, ch = x1 - x0, y1 - y0
        if cw <= 0 or ch <= 0:
            return frames, 1.0
        k = min(S * ratio / cw, S * ratio / ch, 3.0)
        cxm, cym = (x0 + x1) / 2, (y0 + y1) / 2
        out = []
        for f in frames:
            c = new()
            c.alpha_composite(f, (int(S / 2 - cxm), int(S / 2 - cym)))
            out.append(c)
        return out, k


    def save(name, frames, hot):
        frames, k = normalize(frames)
        cb.save_ani(name, frames, hot, scale=k, speed=SPEED)
        made.append(name)
        # 顺带把首帧按同一尺寸存成 PNG：网页按 1:1 显示，和桌面是同一张图
        role = name.split('_')[-1].replace('.ani', '')
        try:
            px = max(8, min(256, int(round(cb.TARGET * k))))
            pv = cb.resize_pa(frames[0], px)
            if px != cb.TARGET:
                base = Image.new('RGBA', (cb.TARGET, cb.TARGET), (0, 0, 0, 0))
                base.alpha_composite(pv, ((cb.TARGET - px) // 2, (cb.TARGET - px) // 2))
                pv = base
            pv.save(os.path.join(cb.OUT, 'preview_%s.png' % role))
        except Exception:                       # noqa: BLE001
            pass

    # 正常选择：红三角 + 角色
    fr = []
    for i, tilt in enumerate((0, 3, 0)):
        cv = char(alt, big, tilt=tilt, dy=bob(i))
        pointer_arrow(cv, RED, RED_D, tip=(12, 14), size=136)
        fr.append(cv)
    save('xiaoba_arrow.ani', fr, (0.045, 0.03))

    # 帮助：蓝三角 + 问号
    fr = []
    for i in range(3):
        cv = char(sp, big, dy=bob(i))
        pointer_arrow(cv, BLUE, BLUE_D, tip=(12, 14), size=126)
        badge(cv, '?', BLUE, (466, 104), 50)
        fr.append(cv)
    save('xiaoba_help.ani', fr, (0.045, 0.03))

    # 后台运行：三个点跳动
    fr = []
    for i in range(6):
        cv = char(alt, (100, 96, 460, 512), dy=bob(i, 12, 6))
        dots(cv, i)
        fr.append(cv)
    save('xiaoba_appstart.ani', fr, (0.5, 0.8))

    # 忙：转圈
    fr = []
    for i in range(10):
        cv = char(sp, (96, 96, 432, 500))
        ring(cv, i * 36)
        fr.append(cv)
    save('xiaoba_wait.ani', fr, (0.5, 0.5))

    # 精确选择：蓝三角 + 角色
    fr = []
    for i in range(3):
        cv = char(alt, big, dy=bob(i))
        pointer_arrow(cv, BLUE, BLUE_D, tip=(12, 14), size=126)
        fr.append(cv)
    save('xiaoba_cross.ani', fr, (0.045, 0.03))

    # 文本选择：竖条 I 形 + 小角色
    fr = []
    for i in range(3):
        cv = new()
        d = ImageDraw.Draw(cv)
        d.line([150, 84, 362, 84], fill=WHITE, width=34)
        d.line([150, 428, 362, 428], fill=WHITE, width=34)
        d.line([150, 84, 362, 84], fill=INK, width=20)
        d.line([150, 428, 362, 428], fill=INK, width=20)
        cv.alpha_composite(char(sp, (152, 112, 360, 406), dy=bob(i, 6, 3), shadow=False))
        fr.append(cv)
    save('xiaoba_ibeam.ani', fr, (0.5, 0.5))

    # 手写：铅笔
    fr = []
    for i in range(3):
        cv = char(alt, (150, 110, 470, 512), dy=bob(i))
        pencil(cv, angle=-34 + (i - 1) * 8, dy=(i - 1) * 6)
        fr.append(cv)
    save('xiaoba_pen.ani', fr, (0.5, 0.5))

    # 不可用：躺倒的小八 + 红叉
    here_dir = os.path.dirname(os.path.abspath(__file__))
    lie_path = os.path.join(here_dir, 'assets', 'pose_lie.png')
    lie = cb.load_sprite(lie_path) if os.path.exists(lie_path) else sp
    fr = []
    for i in range(3):
        cv = char(lie, (128, 118, 456, 470), tilt=(i - 1) * 4, dy=bob(i))
        cross_out(cv, at=(118, 116))
        fr.append(cv)
    save('xiaoba_no.ani', fr, (0.5, 0.5))

    # 垂直调整：上下括号
    fr = []
    for i in range(3):
        cv = char(alt, (156, 120, 358, 448), dy=bob(i, 6))
        side_arcs(cv, True, YELLOW, (156, 120, 358, 448))
        fr.append(cv)
    save('xiaoba_ns.ani', fr, (0.5, 0.5))

    # 水平调整：左右括号
    fr = []
    for i in range(3):
        cv = char(alt, (156, 120, 358, 448), dy=bob(i, 6))
        side_arcs(cv, False, YELLOW, (156, 120, 358, 448))
        fr.append(cv)
    save('xiaoba_we.ani', fr, (0.5, 0.5))

    # 对角调整 ×2
    fr = []
    for i in range(3):
        cv = char(alt, (152, 112, 360, 430), dy=bob(i, 6))
        diag_arcs(cv, (1, 1), BLUE, (152, 112, 360, 430))
        fr.append(cv)
    save('xiaoba_nwse.ani', fr, (0.5, 0.5))
    fr = []
    for i in range(3):
        cv = char(alt, (152, 112, 360, 430), dy=bob(i, 6))
        diag_arcs(cv, (1, -1), BLUE, (152, 112, 360, 430))
        fr.append(cv)
    save('xiaoba_nesw.ani', fr, (0.5, 0.5))

    # 移动：四向
    fr = []
    for i in range(3):
        cv = char(alt, (150, 104, 362, 442), dy=bob(i, 6))
        four_arrows(cv, BLUE, (150, 104, 362, 442))
        fr.append(cv)
    save('xiaoba_all.ani', fr, (0.5, 0.5))

    # 候选 / 向上：红色箭头朝上
    fr = []
    for i in range(3):
        cv = char(sp, (110, 110, 452, 500), dy=bob(i))
        d = ImageDraw.Draw(cv)
        d.polygon([(265, 14), (196, 158), (334, 158)], fill=WHITE)
        d.polygon([(265, 34), (212, 148), (318, 148)], fill=RED)
        fr.append(cv)
    save('xiaoba_up.ani', fr, (0.5, 0.04))

    # 链接选择：蓝三角 + 省略号
    fr = []
    for i in range(3):
        cv = char(alt, big, dy=bob(i))
        pointer_arrow(cv, BLUE, BLUE_D, tip=(12, 14), size=126)
        badge(cv, '···', BLUE, (474, 330), 40)
        fr.append(cv)
    save('xiaoba_hand.ani', fr, (0.045, 0.03))

    # 人员选择
    fr = []
    for i in range(3):
        cv = char(sp, (96, 96, 412, 512), dy=bob(i))
        d = ImageDraw.Draw(cv)
        d.ellipse([376, 96, 462, 182], outline=WHITE, width=16)
        d.ellipse([376, 96, 462, 182], outline=BLUE, width=10)
        d.arc([356, 180, 482, 300], 196, 344, fill=WHITE, width=16)
        d.arc([356, 180, 482, 300], 196, 344, fill=BLUE, width=10)
        fr.append(cv)
    save('xiaoba_person.ani', fr, (0.5, 0.16))

    # 位置：底部尖角
    fr = []
    for i in range(3):
        cv = char(alt, (110, 60, 452, 430), dy=bob(i))
        d = ImageDraw.Draw(cv)
        d.polygon([(300, 492), (252, 418), (348, 418)], fill=WHITE)
        d.polygon([(298, 480), (266, 424), (330, 424)], fill=RED)
        fr.append(cv)
    save('xiaoba_pin.ani', fr, (0.585, 0.96))
    return made


if __name__ == '__main__':
    import sys
    here = os.path.dirname(os.path.abspath(__file__))
    sz = int(sys.argv[1]) if len(sys.argv) > 1 else 96
    out = build(os.path.join(here, 'assets', 'xiaoba.png'),
                os.path.join(here, 'assets', 'xiaoba_open.png'), size=sz)
    print('生成', len(out), '个动图指针 @%dpx' % sz)