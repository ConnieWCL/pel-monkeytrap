"""白底猴子贴图 -> 透明 PNG 游戏素材（仅依赖 Pillow）。
1) 颜色键：近白像素视为背景，做 alpha 渐变去白边
2) 泛洪：只保留从图像边缘可达的白色区域为透明，保护主体内部高光
3) 最大连通块：清掉水印等孤立杂散区域
"""
import glob
import os
from collections import deque
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
W, H = 1024, 1024

JOBS = [
    ("*12-11-16.png", "monkey_peek.png"),   # 探头站姿
    ("*12-11-17.png", "monkey_boss.png"),   # 墨镜 Boss
    ("*12-11-56.png", "monkey_run.png"),    # 奔跑
]


def build_alpha(rgb):
    px = rgb.load()
    # 近白程度：0 = 完全不白, 255 = 纯白
    nearwhite = bytearray(W * H)
    for y in range(H):
        row = y * W
        for x in range(W):
            r, g, b = px[x, y][:3]
            mn = min(r, g, b)
            mx = max(r, g, b)
            if mn > 232 and (mx - mn) < 22:
                nearwhite[row + x] = 255
            elif mn > 205 and (mx - mn) < 30:
                # 白边过渡带，半透明
                nearwhite[row + x] = 128
    # 泛洪：从边缘出发，标记所有连通的近白像素为背景
    bg = bytearray(W * H)
    q = deque()
    for x in range(W):
        for y in (0, H - 1):
            i = y * W + x
            if nearwhite[i] and not bg[i]:
                bg[i] = 1
                q.append(i)
    for y in range(H):
        for x in (0, W - 1):
            i = y * W + x
            if nearwhite[i] and not bg[i]:
                bg[i] = 1
                q.append(i)
    while q:
        i = q.popleft()
        x, y = i % W, i // W
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < W and 0 <= ny < H:
                j = ny * W + nx
                if nearwhite[j] and not bg[j]:
                    bg[j] = 1
                    q.append(j)
    # alpha = 255 - 背景白程度；右下角水印区域直接清空
    alpha = bytearray(W * H)
    for i in range(W * H):
        if bg[i]:
            a = 255 - nearwhite[i]
            if nearwhite[i] >= 255:
                a = 0
            alpha[i] = a
        else:
            alpha[i] = 255
    for y in range(H - 120, H):
        for x in range(W - 210, W):
            alpha[y * W + x] = 0
    # 只保留最大连通的不透明主体（清掉孤立水印/噪点）
    seen = bytearray(W * H)
    best, best_size = None, 0
    for start in range(W * H):
        if alpha[start] < 40 or seen[start]:
            continue
        comp = []
        q = deque([start])
        seen[start] = 1
        while q:
            i = q.popleft()
            comp.append(i)
            x, y = i % W, i // W
            for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
                if 0 <= nx < W and 0 <= ny < H:
                    j = ny * W + nx
                    if alpha[j] >= 40 and not seen[j]:
                        seen[j] = 1
                        q.append(j)
        if len(comp) > best_size:
            best_size, best = len(comp), comp
    keep = set(best or [])
    for i in range(W * H):
        if i not in keep:
            alpha[i] = 0
    return Image.frombytes("L", (W, H), bytes(alpha))


def process(src, out):
    im = Image.open(src).convert("RGB")
    a = build_alpha(im)
    # 二值化 + 1px 收缩：去掉白底残留的半透明白边
    a = a.point(lambda v: 255 if v >= 140 else 0)
    a = a.filter(ImageFilter.MinFilter(3))
    a = a.filter(ImageFilter.GaussianBlur(0.8))
    rgba = im.convert("RGBA")
    rgba.putalpha(a)
    rgba = rgba.crop(rgba.getbbox())
    h = 420
    w = max(1, int(rgba.width * h / rgba.height))
    rgba = rgba.resize((w, h), Image.LANCZOS)
    dst = os.path.join(HERE, out)
    rgba.save(dst, optimize=True)
    solid = sum(1 for v in a.getdata() if v > 8) / (W * H) * 100
    print(out, rgba.size, os.path.getsize(dst), "bytes", "coverage", round(solid, 1), "%")


for pattern, out in JOBS:
    hits = glob.glob(os.path.join(HERE, pattern))
    if not hits:
        raise SystemExit("missing source: " + pattern)
    process(hits[0], out)
