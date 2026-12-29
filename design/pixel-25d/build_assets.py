"""把 tn/ 里的原图打包成游戏素材 → web/public/pixel/ 与 web/src/views/pixel/sprites.ts。
用法:在本目录运行 python3 build_assets.py(需要 pillow numpy scipy)。"""
import json, os, re, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from scipy import ndimage as ndi
from grid import pixelize

ROOT = os.path.abspath("../.."); OUT = f"{ROOT}/web/public/pixel"; os.makedirs(OUT, exist_ok=True)
INK = (36, 29, 34)

def is_key(a):
    a = a.astype(int)
    return (a[..., 0] - a[..., 1] > 90) & (a[..., 2] - a[..., 1] > 90) & (abs(a[..., 0] - a[..., 2]) < 90)

def grow(m, n):
    return np.asarray(Image.fromarray((m * 255).astype("uint8")).filter(ImageFilter.MaxFilter(n))) > 0

def matte(rgb):
    """洋红抠底:去掉边缘混色像素,再压掉残留粉色溢色"""
    a = rgb.astype(int); g = max(3, round(rgb.shape[1] / 450)) | 1
    key = grow(is_key(rgb), g); near = grow(key, g * 2 + 1); lim = a[..., 1] + 18
    spill = near & (np.minimum(a[..., 0], a[..., 2]) > lim)
    for c in (0, 2): a[..., c] = np.where(spill, np.minimum(a[..., c], lim), a[..., c])
    return np.dstack([a, np.where(key, 0, 255)]).astype("uint8")

def split(path, n):
    """按连通域拆成 n 人,小碎片(纸牌、羽毛、光效)归到横向最近的人;返回整张画布大小的 RGBA"""
    a = np.asarray(Image.open(path).convert("RGB")); lab, k = ndi.label(~is_key(a))
    size = ndi.sum(lab > 0, lab, range(1, k + 1)); boxes = ndi.find_objects(lab)
    big = sorted(np.argsort(size)[::-1][:n] + 1, key=lambda b: boxes[b - 1][1].start)
    owner = np.zeros(k + 1, int)
    for i, b in enumerate(big): owner[b] = i + 1
    for j in range(1, k + 1):
        if not owner[j] and size[j - 1] > 40:
            x = (boxes[j - 1][1].start + boxes[j - 1][1].stop) / 2
            owner[j] = 1 + min(range(n), key=lambda i: max(boxes[big[i] - 1][1].start - x, x - boxes[big[i] - 1][1].stop))
    who = owner[lab]; out = []
    for i in range(n):
        b = a.copy(); b[who != i + 1] = (255, 0, 255); out.append(matte(b))
    return out

def shrink(rgba, k, colors, tint=(1, 1, 1)):
    h, w = rgba.shape[:2]; W, H = max(1, round(w * k)), max(1, round(h * k)); a = rgba.astype(float); al = a[..., 3:] / 255
    p = np.asarray(Image.fromarray(np.dstack([a[..., :3] * al, a[..., 3:]]).astype("uint8"), "RGBA").resize((W, H), Image.BOX)).astype(float)
    al = p[..., 3:] / 255; rgb = (np.where(al > 0, p[..., :3] / np.maximum(al, 1e-3), 0) * np.array(tint)).clip(0, 255).astype("uint8")
    on = al[..., 0] > .5; q = Image.fromarray(rgb).quantize(colors, method=Image.MEDIANCUT, kmeans=3, dither=Image.Dither.NONE).convert("RGB")
    return np.dstack([np.asarray(q), on * 255]).astype("uint8")

def bbox(a):
    ys, xs = np.where(a[..., 3] > 0); return xs.min(), ys.min(), xs.max() + 1, ys.max() + 1

def save(im, name):
    im.save(f"{OUT}/{name}.webp", "WEBP", lossless=True, quality=100, method=6)

# ── 人物 ────────────────────────────────────────────────
# 每个姿势:(拆分序号, 面具中心x, 桌沿y[, 叫价牌中心x, y]),坐标都按 1500 宽的图量
S8, S11 = 1500 / 800, 1500 / 1100
def pose(i, cx, by, s, paddle=None): return (i, cx * s, by * s, None if not paddle else (paddle[0] * s, paddle[1] * s))
CHARS = {  # dir: 举牌/面朝的方向;k: 远处座位的缩放(相对 1500 宽)
 "gen":  dict(dir="R", k=.2266, sheet="tn/pose-gen.jpg", n=3, ks=.936, idle=(0, 250, 645), poses=dict(bid=pose(0, 134, 340, S8, (224, 107)), fold=pose(1, 396, 340, S8), win=pose(2, 653, 340, S8))),
 "fox":  dict(dir="L", k=.2683, sheet="tn/pose-fox.jpg", n=3, ks=.693, idle=(1, 568, 622), poses=dict(bid=pose(0, 213, 474, S11, (99, 141)), fold=pose(1, 548, 474, S11), win=pose(2, 922, 474, S11))),
 "idol": dict(dir="L", k=.2139, sheet="tn/pose-idol.jpg", n=3, ks=.985, idle=(2, 938, 622), poses=dict(bid=pose(0, 168, 354, S8, (53, 111)), fold=pose(1, 380, 354, S8), win=pose(2, 638, 354, S8))),
 "jade": dict(dir="L", k=.2502, sheet="tn/pose-jade.jpg", n=3, ks=.967, idle=(3, 1308, 650), poses=dict(bid=pose(0, 126, 359, S8, (62, 113)), fold=pose(1, 453, 359, S8), win=pose(2, 655, 359, S8))),
 "nuo":  dict(dir="L", k=.2720, sheet="tn/pose-nuo.jpg", n=4, ks=1, idle=None, poses=dict(idle=pose(0, 133, 332, S8), bid=pose(1, 310, 332, S8, (250, 104)), fold=pose(2, 471, 332, S8), win=pose(3, 685, 332, S8))),
}
def characters():
    base = split("tn/rB.jpg", 4); man = {}
    for name, c in CHARS.items():
        sheet = split(c["sheet"], c["n"]); man[name] = dict(dir=c["dir"], far={}, near={})
        jobs = {p: (sheet[v[0]], v, c["ks"]) for p, v in c["poses"].items()}
        if c["idle"]: jobs["idle"] = (base[c["idle"][0]], (*c["idle"], None), 1)
        for p, (src, (_, cx, by, pad), ks) in jobs.items():
            u = src.shape[1] / 1500; x0, y0, x1, y1 = bbox(src); cut = src[y0:y1, x0:x1]
            for size, mul in (("far", 1), ("near", 1.2)):
                k = c["k"] * mul * ks / u; s = shrink(cut, k, 44, (.96, .91, .90)); save(Image.fromarray(s, "RGBA"), f"{name}-{p}-{size}")
                e = dict(w=s.shape[1], h=s.shape[0], ax=round((cx * u - x0) * k), ay=round((by * u - y0) * k))
                if pad: e.update(px=round((pad[0] * u - x0) * k), py=round((pad[1] * u - y0) * k))
                man[name][size][p] = e
        # 自己席位上的小头像:截面具部分
        n = np.asarray(Image.open(f"{OUT}/{name}-idle-far.webp").convert("RGBA")); e = man[name]["far"]["idle"]; top = {"gen": 14, "nuo": 6}.get(name, 0)
        im = Image.new("RGBA", (34, 44)); im.paste(Image.fromarray(n), (17 - e["ax"], 1 - top)); save(im, f"{name}-face")
    return man

# ── 房间与桌面 ──────────────────────────────────────────
EDGE = [(0, 290), (117, 230), (234, 188), (399, 188), (523, 230), (640, 290)]
def room():
    r = pixelize(Image.open("tn/room.jpg").convert("RGB"), 640, 360, 56); save(r, "room"); a = np.asarray(r)
    def overlay(dy, xs):
        m = Image.new("1", (640, 360), 0); ImageDraw.Draw(m).polygon([(x, y + dy) for x, y in EDGE] + [(640, 360), (0, 360)], fill=1)
        m = np.asarray(m) & xs; return Image.fromarray(np.dstack([a, m * 255]).astype("uint8"), "RGBA")
    col = np.tile(np.arange(640), (360, 1))
    save(overlay(14, np.ones_like(col, bool)), "table-far"); save(overlay(8, (col < 226) | (col > 407)), "table-near")

# ── 古董图集 ────────────────────────────────────────────
ORDER = [("imperial_porcelain", "imperial_jade"), ("lost_paintings", "silver_ingots"), ("silver_dollars", "copper_coins"), ("seals", "stamps"), ("curios", "paper_money")]
SETS = [s for p in ORDER for s in p]
def antiques():
    src = {}
    def cell(im, box): m = matte(np.asarray(im.crop(box))); x0, y0, x1, y1 = bbox(m); return m[y0:y1, x0:x1]
    for i, pair in enumerate(ORDER):
        im = Image.open(f"tn/ant{i+1}.jpg").convert("RGB"); w, h = im.size
        for r in range(2):
            for c in range(4): src[(pair[r], c)] = cell(im, (c * w // 4, r * h // 2, (c + 1) * w // 4, (r + 1) * h // 2))
    fx = Image.open("tn/fix.jpg").convert("RGB"); w, h = fx.size
    src[("stamps", 3)] = cell(fx, (0, 0, w // 2, h)); src[("copper_coins", 0)] = cell(fx, (w // 2, 0, w, h))
    for tag, cw, ch in (("s", 44, 34), ("l", 64, 64)):
        sheet = Image.new("RGBA", (cw * 4, ch * 10))
        for (sid, c), m in src.items():
            k = min((cw - 2) / m.shape[1], (ch - 2) / m.shape[0]); s = Image.fromarray(shrink(m, k, 26), "RGBA")
            sheet.paste(s, (c * cw + (cw - s.width) // 2, SETS.index(sid) * ch + ch - 1 - s.height if tag == "l" else SETS.index(sid) * ch + (ch - s.height) // 2))
        save(sheet, f"antiques-{tag}")
    # 钞票图案:10 铜钱 / 50 龙洋 / 100 银锭 / 200 银块 / 500 金元宝
    gold = src[("silver_ingots", 3)].astype(float).copy(); lum = gold[..., :3].mean(-1, keepdims=True) / 255
    gold[..., :3] = np.clip(lum * np.array([300, 214, 96]), 0, 255); pics = [src[("copper_coins", 1)], src[("silver_dollars", 1)], src[("silver_ingots", 0)], src[("silver_ingots", 1)], gold.astype("uint8")]
    strip = Image.new("RGBA", (26 * 5, 22))
    for i, m in enumerate(pics):
        s = Image.fromarray(shrink(m, min(24 / m.shape[1], 20 / m.shape[0]), 14), "RGBA"); strip.paste(s, (i * 26 + (26 - s.width) // 2, (22 - s.height) // 2))
    save(strip, "bill-pics")

# ── 小道具:底座、牌堆、盖着的牌 ─────────────────────────
def props():
    im = Image.new("RGBA", (56, 21)); d = ImageDraw.Draw(im); c = 27; w = 27
    d.polygon([(3, 0), (51, 0), (54, 9), (0, 9)], fill=INK); d.polygon([(4, 1), (50, 1), (53, 8), (1, 8)], fill=(142, 58, 44)); d.line((4, 1, 50, 1), fill=(214, 120, 72))
    d.rectangle((0, 9, 54, 15), fill=INK); d.rectangle((1, 9, 53, 13), fill=(104, 40, 36)); d.line((1, 9, 53, 9), fill=(232, 160, 88))
    for x in (5, 49): d.rectangle((x - 5, 14, x + 5, 20), fill=INK); d.rectangle((x - 4, 14, x + 4, 19), fill=(104, 40, 36)); d.line((x - 4, 14, x + 4, 14), fill=(168, 78, 54))
    save(im, "stand")
    def flat(d, X, Y):
        d.polygon([(X + 8, Y), (X + 44, Y), (X + 38, Y + 15), (X, Y + 15)], fill=INK); d.polygon([(X + 9, Y + 1), (X + 42, Y + 1), (X + 37, Y + 13), (X + 2, Y + 13)], fill=(214, 170, 110))
        d.polygon([(X + 10, Y + 2), (X + 40, Y + 2), (X + 36, Y + 12), (X + 4, Y + 12)], fill=(134, 36, 42))
    im = Image.new("RGBA", (49, 26)); d = ImageDraw.Draw(im)
    for i in range(4): flat(d, 3 - i, 9 - i * 3)
    d.ellipse((16, 4, 27, 10), outline=(246, 208, 128)); save(im, "pile")
    im = Image.new("RGBA", (30, 42)); d = ImageDraw.Draw(im)
    d.rectangle((1, 0, 28, 41), fill=INK); d.rectangle((0, 1, 29, 40), fill=INK); d.rectangle((1, 1, 28, 40), fill=(214, 170, 110)); d.rectangle((3, 3, 26, 38), fill=(134, 36, 42)); d.rectangle((5, 5, 24, 36), outline=(178, 76, 62))
    d.ellipse((9, 15, 20, 26), outline=(246, 208, 128)); d.ellipse((12, 18, 17, 23), outline=(246, 208, 128)); save(im, "back")

if __name__ == "__main__":
    room(); antiques(); props(); man = characters()
    os.makedirs(f"{ROOT}/web/src/views/pixel", exist_ok=True)
    open(f"{ROOT}/web/src/views/pixel/sprites.ts", "w").write(
        "// 由 design/pixel-25d/build_assets.py 生成,请勿手改。\n"
        "// ax/ay:面具中心与桌沿在图里的位置;px/py:叫价牌中心。\n"
        "export type Pose = \"idle\" | \"bid\" | \"fold\" | \"win\";\nexport type Size = \"far\" | \"near\";\n"
        "export interface Sprite { w: number; h: number; ax: number; ay: number; px?: number; py?: number }\n"
        "export interface CharDef { dir: \"L\" | \"R\"; far: Record<Pose, Sprite>; near: Record<Pose, Sprite> }\n"
        f"export const SET_ORDER = {json.dumps(SETS)};\nexport const CHARS: Record<string, CharDef> = {json.dumps(man, indent=1)};\n")
    print(sum(os.path.getsize(f"{OUT}/{f}") for f in os.listdir(OUT)) // 1024, "KB,", len(os.listdir(OUT)), "files")
