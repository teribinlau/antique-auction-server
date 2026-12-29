"""人物方向对比:同一房间、同一局面,只换四位对手。"""
import sys, numpy as np
from PIL import Image, ImageDraw
from scipy import ndimage as ndi
import compose as K
from compose import *
from compose2 import TABLE, tint, stand, pile, bubble, acard, table_mask
from layers import antiques, cut, NAMES

def split4(path):
    """按连通域拆成 4 人;飘在外面的小碎片(光效、扑克)归到最近的人"""
    im = Image.open(path).convert("RGB"); a = np.asarray(im).astype(int)
    key = (a[..., 0] - a[..., 1] > 90) & (a[..., 2] - a[..., 1] > 90) & (abs(a[..., 0] - a[..., 2]) < 90)
    lab, n = ndi.label(~key); size = ndi.sum(~key, lab, range(1, n + 1)); big = np.argsort(size)[::-1][:4] + 1
    cx = {b: ndi.center_of_mass(lab == b)[1] for b in big}; big = sorted(big, key=cx.get)
    owner = np.zeros(n + 1, int)
    for i, b in enumerate(big): owner[b] = i + 1
    boxes = ndi.find_objects(lab)
    for k in range(1, n + 1):
        if not owner[k] and size[k - 1] > 150:
            x = (boxes[k - 1][1].start + boxes[k - 1][1].stop) / 2
            owner[k] = 1 + min(range(4), key=lambda i: max(boxes[big[i] - 1][1].start - x, x - boxes[big[i] - 1][1].stop))
    who = owner[lab]; out = []
    for i in range(4):
        b = a.astype("uint8").copy(); b[who != i + 1] = (255, 0, 255); out.append(cut(Image.fromarray(b)))
    return out

# 每位:中心x, 底边y(未裁切坐标), 高, 压上桌面的像素
ROSTER = {
 "A": dict(file="tn/rA.jpg", names=["九爷", "红姐", "龙哥", "小白"], pos=[(150, 246, 120, 8), (252, 196, 96, 9), (386, 198, 112, 12), (508, 250, 128, 5)]),
 "B": dict(file="tn/rB.jpg", names=["霸王", "白狐", "铜神", "玉郎"], pos=[(146, 254, 142, 9), (252, 198, 100, 5), (386, 202, 111, 13), (506, 246, 116, 9)]),
 "C": dict(file="tn/rC.jpg", names=["机关老", "银翼", "铁掌柜", "零号"], pos=[(148, 250, 118, 9), (252, 208, 110, 7), (388, 197, 108, 9), (508, 246, 122, 9)]),
}
PLATE = [(62, 27, 108), (176, 3, 88), (352, 3, 88), (478, 34, 108)]
G = {"imperial_jade": "玉", "lost_paintings": "画", "seals": "印", "curios": "珍"}

def scene(key):
    cfg = ROSTER[key]; room = pixelize(Image.open("tn/room.jpg").convert("RGB"), 640, 360, 56)
    A = antiques(); R = split4(cfg["file"]); tm = table_mask(); im = room.copy(); base = np.asarray(room).copy()
    for i in (1, 2, 0, 3):
        cx, by, h, over = cfg["pos"][i]; s = K.fit(R[i], 400, h, 48)
        if i != 1: s = tint(s, (.93, .88, .87))
        lay = Image.new("RGBA", (640, 360)); lay.paste(s, (cx - s.width // 2, by - h), s); L = np.asarray(lay).copy()
        # 允许手肘和牌压进桌面 over 像素,其余身体被桌沿挡住
        inner = np.zeros_like(tm); inner[over:] = tm[:-over] & tm[over:]
        vis = (L[..., 3] > 0) & ~inner
        sh = np.zeros_like(tm); sh[3:, :] = vis[:-3, :]; sh &= tm & ~vis
        b = np.asarray(im).copy(); b[sh] = (b[sh] * .55).astype("uint8"); b[vis] = L[..., :3][vis]; im = Image.fromarray(b)
    im = im.crop((0, OFF, W, OFF + H)); d = ImageDraw.Draw(im)

    v = K.fit(A["imperial_porcelain_01"], 60, 56, 26); stand(im, 318, 184); im.paste(v, (318 - v.width // 2, 190 - v.height), v)
    pile(im, 214, 180); text(im, 234, 197, "牌堆 14", 12, CREAM, outline=INK, anchor="m")
    panel(im, 5, 5, 68, 20); text(im, 39, 9, "房号 7S46", 12, CREAM, anchor="m")
    ing = K.fit(A["silver_ingots_04"], 20, 12); panel(im, 77, 5, 50, 20); im.paste(ing, (83, 9), ing); text(im, 105, 9, "1/4", 12, CREAM)
    nm = cfg["names"]; panel(im, 535, 5, 100, 20); text(im, 585, 9, f"{nm[1]} 出价 120", 12, CREAM, anchor="m")
    sets = [(11, [("画", 2), ("印", 1), ("邮", 3)], "拍卖人"), (8, [("瓷", 2), ("洋", 4)], None), (6, [("钱", 1), ("珍", 2)], None), (5, [("银", 1), ("邮", 1), ("钞", 4)], None)]
    for i, (px, py, w) in enumerate(PLATE): plate(im, px, py, w, nm[i], sets[i][0], sets[i][1], tag=sets[i][2], hot=i == 1)
    bubble(im, 294, 58 if key != "C" else 34, "120", "left"); text(im, 598, 108, "不跟", 12, (232, 216, 190), scale=2, outline=INK, anchor="m")

    panel(im, 358, 160, 96, 46)
    text(im, 406, 165, "青花龙纹瓶", 12, CREAM, anchor="m"); text(im, 366, 183, "最高价", 12, DIM); text(im, 448, 177, "120", 12, BRASS_HI, scale=2, anchor="r", bold=True)
    y, h = 210, 22
    button(im, 146, y, 56, h, "不跟", "red"); button(im, 210, y, 38, h, "-10", "off")
    panel(im, 251, y - 2, 58, h + 6, fill=(28, 20, 26), hi=(40, 28, 34), lo=(20, 14, 20)); text(im, 281, y, "130", 12, BRASS_HI, scale=2, anchor="m")
    button(im, 312, y, 38, h, "+10"); button(im, 353, y, 44, h, "+100"); button(im, 405, y, 88, h, "出价 130", "gold")
    panel(im, 5, 240, 62, 52, rim=BRASS_HI)
    text(im, 36, 246, "轮到你", 12, BRASS_HI, anchor="m"); text(im, 36, 261, "共 230", 12, CREAM, anchor="m"); text(im, 36, 275, "8 张", 12, DIM, anchor="m")
    for i, cid in enumerate(["imperial_jade_02", "lost_paintings_02", "seals_02", "curios_01"]): acard(im, 72 + i * 54, 238, A[cid], NAMES[cid], G[cid[:-3]])
    pic = {"100": K.fit(A["silver_ingots_01"], 25, 17, 12), "50": K.fit(A["silver_dollars_02"], 19, 19, 12), "10": K.fit(A["copper_coins_02"], 19, 19, 12)}
    for i, b in enumerate(["100", "50", "50", "10", "10", "10", "废", "废"]): bill(im, 290 + i * 35, 238, b, pic.get(b))
    button(im, 580, 239, 55, 22, "消息 42"); button(im, 580, 267, 55, 22, "竖屏版")
    return im

def bill(im, x, y, b, s):
    d = ImageDraw.Draw(im); c = BILL[b]
    d.rectangle((x + 1, y, x + 35, y + 56), fill=INK); d.rectangle((x, y + 1, x + 36, y + 55), fill=INK)
    d.rectangle((x + 1, y + 1, x + 35, y + 55), fill=c); d.rectangle((x + 3, y + 3, x + 33, y + 53), fill=(246, 232, 200) if s else (204, 198, 188))
    d.rectangle((x + 5, y + 25, x + 31, y + 51), outline=c)
    if s: text(im, x + 18, y + 6, b, 8, c, scale=2, anchor="m"); im.paste(s, (x + 18 - s.width // 2, y + 38 - s.height // 2), s); return
    text(im, x + 18, y + 8, "废", 12, c, anchor="m")
    for k in range(15):
        for q in (0, 1): d.point((x + 11 + k + q, y + 31 + k), fill=(178, 56, 50)); d.point((x + 25 - k + q, y + 31 + k), fill=(178, 56, 50))

if __name__ == "__main__":
    for k in sys.argv[1:] or "ABC":
        im = scene(k); im.save(f"r{k}_640.png"); im.resize((1920, 888), 0).save(f"r{k}_x3.png"); im.resize((2560, 1184), 0).save(f"r{k}_x4.png")
