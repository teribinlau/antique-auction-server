"""2.5D 像素目标画面合成:640x296 逻辑像素(手机横屏 844x390 的比例),整数放大 4 倍输出。
字体取自 npm 包 @fontsource/fusion-pixel-{12,10,8}px-proportional-sc(OFL),转成 ttf/{字号}-{extra,latin}.ttf。
"""
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from grid import pixelize

W, H, OFF = 640, 296, 38
INK = (36, 29, 34)
BRASS, BRASS_HI, BRASS_LO = (201, 146, 72), (246, 208, 128), (122, 78, 42)
LAC, LAC_HI, LAC_LO = (58, 27, 32), (92, 42, 44), (38, 18, 25)
CREAM, DIM = (250, 236, 204), (196, 168, 136)
SETS = {"画": (133, 110, 84), "玉": (44, 138, 108), "瓷": (58, 100, 176), "银": (112, 126, 142),
        "洋": (90, 112, 150), "钱": (164, 104, 48), "印": (178, 56, 50), "邮": (62, 134, 104),
        "珍": (150, 118, 82), "钞": (146, 132, 72)}
BILL = {"500": (186, 134, 28), "200": (184, 76, 60), "100": (124, 78, 176), "50": (46, 104, 170),
        "10": (54, 128, 76), "废": (112, 108, 112)}

TOP = {12: 2, 10: 3, 8: 1}
FONTS = {}
def font(size, latin):
    k = (size, latin)
    if k not in FONTS:
        FONTS[k] = ImageFont.truetype(f"ttf/{size}-{'latin' if latin else 'extra'}.ttf", size)
    return FONTS[k]

def mask(s, size):
    """逐字挑字体,渲染成 1bit 蒙版(中文与拉丁分属两个子集文件)"""
    x, parts = 0, []
    for ch in s:
        f = font(size, ord(ch) < 0x250)
        parts.append((x, ch, f)); x += max(1, round(f.getlength(ch)))
    m = Image.new("1", (max(1, x), size + 3), 0)
    d = ImageDraw.Draw(m); d.fontmode = "1"
    for px, ch, f in parts:
        d.text((px, 0), ch, font=f, fill=1)
    return m

def text(im, x, y, s, size=12, col=CREAM, scale=1, outline=None, bold=False, anchor="l", shadow=None):
    m = mask(s, size)
    bb = m.getbbox() or (0, 0, 1, 1)
    top = TOP[size]
    m = m.crop((0, top, bb[2], top + size))
    if bold:
        b = Image.new("1", (m.width + 1, m.height), 0); b.paste(1, (0, 0), m); b.paste(1, (1, 0), m); m = b
    if scale > 1:
        m = m.resize((m.width * scale, m.height * scale), 0)
    if anchor == "m": x -= m.width // 2
    if anchor == "r": x -= m.width
    if outline:
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                im.paste(outline, (x + dx * (scale if scale > 1 else 1), y + dy * (scale if scale > 1 else 1)), m)
    if shadow: im.paste(shadow, (x + scale, y + scale), m)
    im.paste(col, (x, y), m)
    return m.width

def tw(s, size=12): return mask(s, size).width

def panel(im, x, y, w, h, fill=LAC, hi=LAC_HI, lo=LAC_LO, rim=BRASS, rim_hi=BRASS_HI, rim_lo=BRASS_LO):
    """黑描边 + 黄铜边 + 漆面,切角 2px"""
    d = ImageDraw.Draw(im)
    d.rectangle((x + 2, y, x + w - 3, y + h - 1), fill=INK); d.rectangle((x, y + 2, x + w - 1, y + h - 3), fill=INK)
    d.rectangle((x + 1, y + 1, x + w - 2, y + h - 2), fill=INK)
    d.rectangle((x + 2, y + 1, x + w - 3, y + h - 2), fill=rim); d.rectangle((x + 1, y + 2, x + w - 2, y + h - 3), fill=rim)
    d.line((x + 2, y + 1, x + w - 3, y + 1), fill=rim_hi); d.line((x + 2, y + h - 2, x + w - 3, y + h - 2), fill=rim_lo)
    d.rectangle((x + 2, y + 2, x + w - 3, y + h - 3), fill=INK)
    d.rectangle((x + 3, y + 3, x + w - 4, y + h - 4), fill=fill)
    d.line((x + 3, y + 3, x + w - 4, y + 3), fill=hi); d.line((x + 3, y + h - 4, x + w - 4, y + h - 4), fill=lo)

def button(im, x, y, w, h, label, kind="wood", size=12, scale=1):
    pal = {"gold": ((226, 162, 62), (255, 222, 132), (160, 96, 38), INK), "red": ((158, 48, 46), (214, 92, 76), (100, 28, 36), CREAM),
           "wood": ((112, 68, 46), (160, 104, 68), (72, 40, 34), CREAM), "off": ((66, 48, 46), (82, 62, 58), (50, 36, 38), (132, 110, 98))}[kind]
    d = ImageDraw.Draw(im)
    d.rectangle((x + 1, y, x + w - 2, y + h + 2), fill=INK); d.rectangle((x, y + 1, x + w - 1, y + h + 1), fill=INK)
    d.rectangle((x + 1, y + 1, x + w - 2, y + h + 1), fill=pal[2])
    d.rectangle((x + 1, y + 1, x + w - 2, y + h - 2), fill=pal[0])
    d.line((x + 2, y + 1, x + w - 3, y + 1), fill=pal[1]); d.line((x + 1, y + 2, x + 1, y + h - 3), fill=pal[1])
    text(im, x + w // 2, y + (h - 12 * scale) // 2, label, size, pal[3], scale=scale, anchor="m")

def cardicon(im, x, y):
    d = ImageDraw.Draw(im)
    for i in (3, 0):
        d.rectangle((x + i, y, x + i + 7, y + 10), fill=INK); d.rectangle((x + i + 1, y + 1, x + i + 6, y + 9), fill=(150, 44, 48))
        d.rectangle((x + i + 3, y + 4, x + i + 4, y + 6), fill=BRASS_HI)

def setchip(im, x, y, glyph, n):
    """套系进度:字牌 + 4 格刻度,集齐时整块镶金"""
    d = ImageDraw.Draw(im); done = n >= 4
    d.rectangle((x, y, x + 16, y + 20), fill=BRASS_HI if done else INK)
    d.rectangle((x + 1, y + 1, x + 15, y + 14), fill=SETS[glyph])
    text(im, x + 3, y + 2, glyph, 12, (255, 252, 240))
    d.rectangle((x + 1, y + 15, x + 15, y + 19), fill=INK)
    for i in range(4):
        d.rectangle((x + 2 + i * 3 + i // 2, y + 16, x + 3 + i * 3 + i // 2, y + 18), fill=BRASS_HI if i < n else (92, 70, 66))

def plate(im, x, y, w, name, cards, sets, tag=None, hot=False):
    panel(im, x, y, w, 46, rim=BRASS_HI if hot else BRASS)
    nx = x + 7 + text(im, x + 7, y + 6, name, 12, CREAM) + 5
    if tag:
        t = tw(tag, 10); ImageDraw.Draw(im).rectangle((nx, y + 5, nx + t + 3, y + 17), fill=(158, 48, 46))
        text(im, nx + 2, y + 7, tag, 10, CREAM)
    for i, (g, n) in enumerate(sets): setchip(im, x + 7 + i * 18, y + 21, g, n)
    cx = x + w - 9 - tw(f"×{cards}", 12)
    text(im, cx, y + 25, f"×{cards}", 12, BRASS_HI, bold=True); cardicon(im, cx - 14, y + 25)

def sprites():
    sh = Image.open("sprites.jpg").convert("RGB"); w, h = sh.size
    out = {}
    names = [["jade", "coin", "seal", "ingot"], ["note", "back", "gavel", "dollars"]]
    for r in range(2):
        for c in range(4):
            cell = sh.crop((c * w // 4, r * h // 2, (c + 1) * w // 4, (r + 1) * h // 2)).resize((w // 16, h // 8), Image.BOX)
            a = np.asarray(cell).astype(int)
            key = (a[..., 0] - a[..., 1] > 70) & (a[..., 2] - a[..., 1] > 70)
            ys, xs = np.where(~key)
            box = (xs.min(), ys.min(), xs.max() + 1, ys.max() + 1)
            rgba = np.dstack([a, np.where(key, 0, 255)]).astype("uint8")
            out[names[r][c]] = Image.fromarray(rgba, "RGBA").crop(box)
    return out

def fit(sp, maxw, maxh, colors=20):
    """缩到逻辑像素并压成二值透明,边缘不留洋红"""
    k = min(maxw / sp.width, maxh / sp.height)
    w, h = max(1, round(sp.width * k)), max(1, round(sp.height * k))
    a = np.asarray(sp).astype(float); al = a[..., 3:] / 255
    pm = Image.fromarray(np.dstack([a[..., :3] * al, a[..., 3:]]).astype("uint8"), "RGBA").resize((w, h), Image.BOX)
    p = np.asarray(pm).astype(float); al = p[..., 3:] / 255
    rgb = np.where(al > 0, p[..., :3] / np.maximum(al, 1e-3), 0).clip(0, 255).astype("uint8")
    q = Image.fromarray(rgb).quantize(colors, method=Image.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE).convert("RGB")
    q.putalpha(Image.fromarray(((al[..., 0] > .5) * 255).astype("uint8")))
    return q

def background():
    p = pixelize(Image.open("scene_v2.jpg").convert("RGB"), 640, 360, 56)
    a = np.asarray(p).copy()
    # 去掉第二个(较淡的)月亮:把圆内偏灰的像素换成同一行窗外夜色
    for y in range(75, 94):
        for x in range(229, 246):
            r, g, b = (int(v) for v in a[y, x])
            if r > 60 and r > b * .55: a[y, x] = a[y, 248] if a[y, 248][2] > 60 else a[98, 238]
    return Image.fromarray(a).crop((0, OFF, W, OFF + H))

def compose():
    im = background(); sp = sprites(); d = ImageDraw.Draw(im)

    # 顶角:房号 / 白银进度 / 最新消息
    panel(im, 6, 5, 70, 20); text(im, 41, 9, "房号 7S46", 12, CREAM, anchor="m")
    panel(im, 80, 5, 56, 20); ing = fit(sp["ingot"], 20, 12); im.paste(ing, (87, 9), ing); text(im, 111, 9, "2/4", 12, CREAM)
    panel(im, 524, 5, 110, 20); text(im, 579, 9, "苏小姐 出价 120", 12, CREAM, anchor="m")

    # 三位对手
    plate(im, 112, 36, 108, "陈老板", 11, [("画", 2), ("印", 1), ("邮", 3)], tag="拍卖人")
    plate(im, 342, 52, 88, "苏小姐", 8, [("瓷", 2), ("洋", 4)], hot=True)
    plate(im, 436, 34, 106, "白公子", 5, [("银", 1), ("珍", 2), ("钞", 4)])
    # 苏小姐的叫价气泡
    x, y, w, h = 229, 60, 52, 32
    d.rectangle((x + 2, y, x + w - 3, y + h - 1), fill=INK); d.rectangle((x, y + 2, x + w - 1, y + h - 3), fill=INK)
    d.rectangle((x + 2, y + 1, x + w - 3, y + h - 2), fill=CREAM); d.rectangle((x + 1, y + 2, x + w - 2, y + h - 3), fill=CREAM)
    for i in range(7):
        d.line((x + w - 1, y + 13 + i, x + w + 6 - i, y + 13 + i), fill=CREAM); d.point((x + w + 7 - i, y + 13 + i), fill=INK)
    d.line((x + w, y + 12, x + w + 7, y + 12), fill=INK); d.point((x + w - 1, y + 13), fill=CREAM)
    text(im, x + w // 2, y + 5, "120", 12, (158, 48, 46), scale=2, anchor="m")
    # 白公子本轮退出
    text(im, 560, 104, "不跟", 12, (232, 216, 190), scale=2, outline=INK, anchor="m")

    text(im, 258, 192, "牌堆 23", 12, CREAM, outline=INK, anchor="m")

    # 拍品价牌
    panel(im, 350, 118, 80, 80)
    text(im, 390, 125, "青花龙纹瓶", 12, CREAM, anchor="m")
    text(im, 390, 140, "瓷器 650分", 12, (150, 190, 236), anchor="m")
    d.line((358, 155, 421, 155), fill=BRASS_LO)
    text(im, 390, 159, "最高价", 12, DIM, anchor="m")
    text(im, 390, 172, "120", 12, BRASS_HI, scale=2, anchor="m", bold=True)

    # 出价条
    y, h = 206, 24
    button(im, 148, y, 56, h, "不跟", "red")
    button(im, 212, y, 38, h, "-10", "off")
    panel(im, 253, y - 2, 58, h + 6, fill=(28, 20, 26), hi=(40, 28, 34), lo=(20, 14, 20)); text(im, 283, y + 1, "130", 12, BRASS_HI, scale=2, anchor="m")
    button(im, 314, y, 38, h, "+10"); button(im, 355, y, 44, h, "+100")
    button(im, 407, y, 88, h, "出价 130", "gold")

    # 我的席位
    panel(im, 5, 240, 62, 52, rim=BRASS_HI)
    text(im, 36, 246, "轮到你", 12, BRASS_HI, anchor="m")
    text(im, 36, 261, "共 230", 12, CREAM, anchor="m"); text(im, 36, 275, "8 张", 12, DIM, anchor="m")

    # 我的古董
    ants = [("jade", "和田玉璧", "玉"), ("ingot", "船形官银", "银"), ("coin", "咸丰重宝", "钱"), ("seal", "螭钮印章", "印")]
    for i, (k, nm, g) in enumerate(ants):
        x, y = 72 + i * 54, 238
        c = SETS[g]; dk = tuple(int(v * .38) for v in c); hi = tuple(min(255, int(v * 1.35)) for v in c); lo = tuple(int(v * .62) for v in c)
        d.rectangle((x + 1, y, x + 51, y + 56), fill=INK); d.rectangle((x, y + 1, x + 52, y + 55), fill=INK)
        d.rectangle((x + 1, y + 1, x + 51, y + 55), fill=c); d.line((x + 2, y + 1, x + 50, y + 1), fill=hi)
        d.rectangle((x + 3, y + 3, x + 49, y + 38), fill=INK); d.rectangle((x + 4, y + 4, x + 48, y + 37), fill=dk)
        d.rectangle((x + 1, y + 40, x + 51, y + 55), fill=lo)
        s = fit(sp[k], 38, 31); im.paste(s, (x + 26 - s.width // 2, y + 21 - s.height // 2), s)
        text(im, x + 26, y + 42, nm, 12, (255, 252, 240), anchor="m")

    # 我的钞票:颜色 + 图案双重区分面值
    pic = {"100": fit(sp["ingot"], 25, 16, 12), "50": fit(sp["dollars"], 23, 17, 12), "10": fit(sp["coin"], 18, 18, 12)}
    for i, v in enumerate(["100", "50", "50", "10", "10", "10", "废", "废"]):
        x, y, c = 290 + i * 35, 238, BILL[v]
        d.rectangle((x + 1, y, x + 35, y + 56), fill=INK); d.rectangle((x, y + 1, x + 36, y + 55), fill=INK)
        d.rectangle((x + 1, y + 1, x + 35, y + 55), fill=c)
        d.rectangle((x + 3, y + 3, x + 33, y + 53), fill=(246, 232, 200) if v != "废" else (204, 198, 188))
        d.rectangle((x + 5, y + 25, x + 31, y + 51), outline=c)
        if v == "废":
            text(im, x + 18, y + 8, "废", 12, c, anchor="m")
            for k in range(15):
                for q in (0, 1): d.point((x + 11 + k + q, y + 31 + k), fill=(178, 56, 50)); d.point((x + 25 - k + q, y + 31 + k), fill=(178, 56, 50))
        else:
            text(im, x + 18, y + 6, v, 8, c, scale=2, anchor="m")
            s = pic[v]; im.paste(s, (x + 18 - s.width // 2, y + 38 - s.height // 2), s)

    button(im, 580, 239, 55, 22, "消息 42"); button(im, 580, 267, 55, 22, "竖屏版")
    return im

if __name__ == "__main__":
    im = compose(); im.save("target_640.png")
    im.resize((W * 4, H * 4), 0).save("target_x4.png"); im.resize((W * 3, H * 3), 0).save("target_x3.png")
    print(len(im.getcolors(65536) or []), "colours")
