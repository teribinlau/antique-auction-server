"""分层版「拍卖进行中」:房间、人物、拍品、界面各自独立,座位按人数排。"""
import sys, numpy as np
from PIL import Image, ImageDraw
import compose as K
from compose import *
from layers import antiques, rivals, NAMES

# 桌面多边形(逻辑坐标,640x360):人物画在桌子后面,被桌沿挡住
TABLE = [(234, 188), (399, 188), (523, 230), (640, 290), (640, 360), (0, 360), (0, 290), (117, 230)]
WHO = [("陈老板", 0), ("苏小姐", 1), ("金掌柜", 2), ("白公子", 3)]
#            人物, 中心x, 头顶y, 高, 名牌x, 名牌y(裁切后)
SEATS = {4: [(0, 142, 128, 104, 60, 40), (1, 256, 113, 86, 176, 24), (2, 380, 113, 86, 352, 24), (3, 500, 124, 108, 478, 38)],
         3: [(0, 142, 128, 104, 92, 40), (1, 318, 104, 92, 356, 58), (3, 500, 124, 108, 448, 34)],
         1: [(1, 318, 104, 92, 356, 58)]}

def table_mask():
    m = Image.new("1", (640, 360), 0); ImageDraw.Draw(m).polygon(TABLE, fill=1); return np.asarray(m)

def tint(sp, k):
    a = np.asarray(sp).astype(float); a[..., :3] *= np.array(k); return Image.fromarray(a.clip(0, 255).astype("uint8"), "RGBA")

def stand(im, cx, y):
    d = ImageDraw.Draw(im); w = 27
    d.polygon([(cx - w + 3, y), (cx + w - 3, y), (cx + w, y + 9), (cx - w, y + 9)], fill=INK)
    d.polygon([(cx - w + 4, y + 1), (cx + w - 4, y + 1), (cx + w - 1, y + 8), (cx - w + 1, y + 8)], fill=(142, 58, 44))
    d.line((cx - w + 4, y + 1, cx + w - 4, y + 1), fill=(214, 120, 72))
    d.rectangle((cx - w, y + 9, cx + w, y + 19), fill=INK); d.rectangle((cx - w + 1, y + 9, cx + w - 1, y + 13), fill=(104, 40, 36))
    d.line((cx - w + 1, y + 9, cx + w - 1, y + 9), fill=(232, 160, 88))
    d.rectangle((cx - w + 2, y + 14, cx + w - 2, y + 15), fill=(70, 28, 30))
    for s in (-1, 1):
        x0 = cx + s * (w - 5); d.rectangle((x0 - 4, y + 14, x0 + 4, y + 18), fill=(104, 40, 36)); d.line((x0 - 4, y + 14, x0 + 4, y + 14), fill=(168, 78, 54))
    d.rectangle((cx - w + 11, y + 17, cx + w - 11, y + 19), fill=(74, 82, 34))

def pile(im, x, y):
    d = ImageDraw.Draw(im)
    for i in range(4):
        X, Y = x - i, y - i * 3
        d.polygon([(X + 8, Y), (X + 44, Y), (X + 38, Y + 15), (X, Y + 15)], fill=INK)
        d.polygon([(X + 9, Y + 1), (X + 42, Y + 1), (X + 37, Y + 13), (X + 2, Y + 13)], fill=(214, 170, 110))
        d.polygon([(X + 10, Y + 2), (X + 40, Y + 2), (X + 36, Y + 12), (X + 4, Y + 12)], fill=(134, 36, 42))
    X, Y = x - 3, y - 9
    d.ellipse((X + 16, Y + 4, X + 27, Y + 10), outline=BRASS_HI)

def bubble(im, x, y, s, side):
    d = ImageDraw.Draw(im); w, h = 50, 30
    d.rectangle((x + 2, y, x + w - 3, y + h - 1), fill=INK); d.rectangle((x, y + 2, x + w - 1, y + h - 3), fill=INK)
    d.rectangle((x + 2, y + 1, x + w - 3, y + h - 2), fill=CREAM); d.rectangle((x + 1, y + 2, x + w - 2, y + h - 3), fill=CREAM)
    for i in range(7):
        if side == "left": d.line((x - 7 + i, y + 12 + i, x + 1, y + 12 + i), fill=CREAM); d.point((x - 8 + i, y + 12 + i), fill=INK)
        else: d.line((x + w - 2, y + 12 + i, x + w + 6 - i, y + 12 + i), fill=CREAM); d.point((x + w + 7 - i, y + 12 + i), fill=INK)
    text(im, x + w // 2, y + 4, s, 12, (158, 48, 46), scale=2, anchor="m")

def compose2(n=4):
    room = pixelize(Image.open("tn/room.jpg").convert("RGB"), 640, 360, 56)
    A = antiques(); R = rivals(); tm = table_mask()
    base = np.asarray(room).copy(); im = room.copy()
    for who, cx, top, h, *_ in SEATS[n]:
        s = K.fit(R[who], 400, h, 40)
        s = tint(s, (1.0, .97, .92) if who == 1 else (.90, .82, .80))
        im.paste(s, (cx - s.width // 2, top), s)
    a = np.asarray(im).copy(); a[tm] = base[tm]                       # 桌面盖住人物下半身
    im = Image.fromarray(a).crop((0, OFF, W, OFF + H)); d = ImageDraw.Draw(im)

    data = {0: (11, [("画", 2), ("印", 1), ("邮", 3)], "拍卖人", 108), 1: (8, [("瓷", 2), ("洋", 4)], None, 90),
            2: (6, [("钱", 1), ("珍", 2)], None, 90), 3: (5, [("银", 1), ("邮", 1), ("钞", 4)], None, 108)}

    # 桌面:拍品、牌堆
    v = K.fit(A["imperial_porcelain_01"], 60, 62, 26); stand(im, 318, 182); im.paste(v, (318 - v.width // 2, 188 - v.height), v)
    pile(im, 212, 175); text(im, 232, 193, f"牌堆 {39 - sum(k for w, *_ in SEATS[n] for _, k in data[w][1]) - 4}", 12, CREAM, outline=INK, anchor="m")

    # 顶角
    panel(im, 5, 5, 68, 20); text(im, 39, 9, "房号 7S46", 12, CREAM, anchor="m")
    ing = K.fit(A["silver_ingots_04"], 20, 12); panel(im, 5, 28, 50, 20); im.paste(ing, (11, 32), ing); text(im, 33, 32, "1/4", 12, CREAM)
    panel(im, 527, 5, 108, 20); text(im, 581, 9, "苏小姐 出价 120", 12, CREAM, anchor="m")

    names = {i: nm for nm, i in WHO}
    for who, cx, top, h, px, py in SEATS[n]:
        cards, sets, tag, w = data[who]
        plate(im, px, py, w, names[who], cards, sets, tag=tag, hot=who == 1)
    if n == 4: bubble(im, 296, 78, "120", "left")
    else: bubble(im, 226, 62, "120", "right")
    if n > 1: text(im, 584, 112, "不跟", 12, (232, 216, 190), scale=2, outline=INK, anchor="m")

    # 拍品价牌
    panel(im, 358, 150, 96, 55)
    text(im, 406, 156, "青花龙纹瓶", 12, CREAM, anchor="m")
    text(im, 366, 171, "最高价", 12, DIM); text(im, 366, 186, "650分", 12, (150, 190, 236))
    text(im, 448, 174, "120", 12, BRASS_HI, scale=2, anchor="r", bold=True)

    y, h = 209, 23
    button(im, 146, y, 56, h, "不跟", "red"); button(im, 210, y, 38, h, "-10", "off")
    panel(im, 251, y - 2, 58, h + 6, fill=(28, 20, 26), hi=(40, 28, 34), lo=(20, 14, 20)); text(im, 281, y, "130", 12, BRASS_HI, scale=2, anchor="m")
    button(im, 312, y, 38, h, "+10"); button(im, 353, y, 44, h, "+100"); button(im, 405, y, 88, h, "出价 130", "gold")

    panel(im, 5, 240, 62, 52, rim=BRASS_HI)
    text(im, 36, 246, "轮到你", 12, BRASS_HI, anchor="m"); text(im, 36, 261, "共 230", 12, CREAM, anchor="m"); text(im, 36, 275, "8 张", 12, DIM, anchor="m")
    G = {"imperial_jade": "玉", "lost_paintings": "画", "stamps": "邮", "curios": "珍", "seals": "印", "imperial_porcelain": "瓷",
         "silver_ingots": "银", "silver_dollars": "洋", "copper_coins": "钱", "paper_money": "钞"}
    for i, cid in enumerate(["imperial_jade_02", "lost_paintings_02", "seals_02", "curios_01"]):
        acard(im, 72 + i * 54, 238, A[cid], NAMES[cid], G[cid[:-3]])

    pic = {"100": K.fit(A["silver_ingots_01"], 25, 17, 12), "50": K.fit(A["silver_dollars_02"], 19, 19, 12), "10": K.fit(A["copper_coins_02"], 19, 19, 12)}
    for i, b in enumerate(["100", "50", "50", "10", "10", "10", "废", "废"]):
        x, y, c = 290 + i * 35, 238, BILL[b]
        d.rectangle((x + 1, y, x + 35, y + 56), fill=INK); d.rectangle((x, y + 1, x + 36, y + 55), fill=INK)
        d.rectangle((x + 1, y + 1, x + 35, y + 55), fill=c)
        d.rectangle((x + 3, y + 3, x + 33, y + 53), fill=(246, 232, 200) if b != "废" else (204, 198, 188))
        d.rectangle((x + 5, y + 25, x + 31, y + 51), outline=c)
        if b == "废":
            text(im, x + 18, y + 8, "废", 12, c, anchor="m")
            for k in range(15):
                for q in (0, 1): d.point((x + 11 + k + q, y + 31 + k), fill=(178, 56, 50)); d.point((x + 25 - k + q, y + 31 + k), fill=(178, 56, 50))
        else:
            text(im, x + 18, y + 6, b, 8, c, scale=2, anchor="m"); s = pic[b]; im.paste(s, (x + 18 - s.width // 2, y + 38 - s.height // 2), s)
    button(im, 580, 239, 55, 22, "消息 42"); button(im, 580, 267, 55, 22, "竖屏版")
    return im

def acard(im, x, y, sp, nm, g):
    d = ImageDraw.Draw(im); c = SETS[g]
    dk = tuple(int(v * .34) for v in c); hi = tuple(min(255, int(v * 1.35)) for v in c); lo = tuple(int(v * .62) for v in c)
    d.rectangle((x + 1, y, x + 51, y + 56), fill=INK); d.rectangle((x, y + 1, x + 52, y + 55), fill=INK)
    d.rectangle((x + 1, y + 1, x + 51, y + 55), fill=c); d.line((x + 2, y + 1, x + 50, y + 1), fill=hi)
    d.rectangle((x + 3, y + 3, x + 49, y + 38), fill=INK); d.rectangle((x + 4, y + 4, x + 48, y + 37), fill=dk)
    d.rectangle((x + 1, y + 40, x + 51, y + 55), fill=lo)
    s = K.fit(sp, 42, 32, 24); im.paste(s, (x + 26 - s.width // 2, y + 21 - s.height // 2), s)
    f = 12 if tw(nm, 12) <= 50 else 10 if tw(nm, 10) <= 50 else 8
    text(im, x + 26, y + 42 + (12 - f) // 2, nm, f, (255, 252, 240), anchor="m")

def album():
    """40 件古董图鉴,按套系分值从高到低"""
    A = antiques(); order = [("lost_paintings", "画", 1000), ("imperial_jade", "玉", 800), ("imperial_porcelain", "瓷", 650), ("silver_ingots", "银", 500), ("silver_dollars", "洋", 350),
                             ("copper_coins", "钱", 250), ("seals", "印", 160), ("stamps", "邮", 90), ("curios", "珍", 40), ("paper_money", "钞", 10)]
    im = Image.new("RGB", (560, 344), (30, 20, 28)); d = ImageDraw.Draw(im)
    for i, (sid, g, sc) in enumerate(order):
        x0, y0 = 8 + (i % 2) * 276, 8 + (i // 2) * 67
        panel(im, x0, y0 - 2, 270, 64)
        d.rectangle((x0 + 7, y0 + 5, x0 + 39, y0 + 37), fill=INK); d.rectangle((x0 + 8, y0 + 6, x0 + 38, y0 + 36), fill=SETS[g])
        text(im, x0 + 23, y0 + 9, g, 12, (255, 252, 240), scale=2, anchor="m"); text(im, x0 + 23, y0 + 43, str(sc), 12, BRASS_HI, anchor="m")
        for c in range(4):
            cid = f"{sid}_0{c+1}"; acard(im, x0 + 46 + c * 55, y0 + 1, A[cid], NAMES[cid], g)
    return im

if __name__ == "__main__":
    for n in (4, 3):
        im = compose2(n); im.save(f"p{n+1}_640.png"); im.resize((1920, 888), 0).save(f"p{n+1}_x3.png"); im.resize((2560, 1184), 0).save(f"p{n+1}_x4.png")
    al = album(); al.resize((al.width * 4, al.height * 4), 0).save("album_x4.png"); al.resize((al.width * 3, al.height * 3), 0).save("album_x3.png")
