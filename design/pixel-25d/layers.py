"""分层素材:空房间 / 四位对手 / 40 件古董,全部落到同一像素网格。"""
import re, subprocess, numpy as np
from PIL import Image, ImageDraw, ImageFilter
from grid import pixelize
ORDER = [("imperial_porcelain", "imperial_jade"), ("lost_paintings", "silver_ingots"), ("silver_dollars", "copper_coins"),
         ("seals", "stamps"), ("curios", "paper_money")]
REPO = "/home/user/antique-auction-server/"
NAMES = dict(re.findall(r'cardId: "([a-z_0-9]+)", cardName: "([^"]+)"', open(REPO + "game_logic.js").read()))

def cut(cell):
    """洋红抠底,返回贴边裁好的 RGBA"""
    a = np.asarray(cell.convert("RGB")).astype(int)
    key = (a[..., 0] - a[..., 1] > 90) & (a[..., 2] - a[..., 1] > 90) & (abs(a[..., 0] - a[..., 2]) < 90)
    # 边缘混了洋红的过渡像素一并去掉,再压掉残留的粉色溢色
    grow = max(3, round(cell.width / 170)) | 1
    key = np.asarray(Image.fromarray((key * 255).astype("uint8")).filter(ImageFilter.MaxFilter(grow))) > 0
    near = np.asarray(Image.fromarray((key * 255).astype("uint8")).filter(ImageFilter.MaxFilter(grow * 2 + 1))) > 0
    spill = near & (np.minimum(a[..., 0], a[..., 2]) - a[..., 1] > 18)
    lim = a[..., 1] + 18
    a[..., 0] = np.where(spill, np.minimum(a[..., 0], lim), a[..., 0]); a[..., 2] = np.where(spill, np.minimum(a[..., 2], lim), a[..., 2])
    ys, xs = np.where(~key)
    return Image.fromarray(np.dstack([a, np.where(key, 0, 255)]).astype("uint8"), "RGBA").crop((xs.min(), ys.min(), xs.max() + 1, ys.max() + 1))

def antiques():
    out = {}
    for i, pair in enumerate(ORDER):
        im = Image.open(f"tn/ant{i+1}.jpg").convert("RGB"); w, h = im.size
        for r in range(2):
            for c in range(4):
                out[f"{pair[r]}_0{c+1}"] = cut(im.crop((c * w // 4, r * h // 2, (c + 1) * w // 4, (r + 1) * h // 2)))
    fx = Image.open("tn/fix.jpg").convert("RGB"); w, h = fx.size
    out["stamps_04"] = cut(fx.crop((0, 0, w // 2, h))); out["copper_coins_01"] = cut(fx.crop((w // 2, 0, w, h)))
    return out

def rivals():
    im = Image.open("tn/rivals.jpg").convert("RGB"); w, h = im.size
    xs = [0, .255, .495, .745, 1]
    return [cut(im.crop((int(xs[i] * w), 0, int(xs[i + 1] * w), h))) for i in range(4)]
