"""
yt/make_ep1.py ― YouTube 長編 第1話「お客様は、神様ですか？」を組み立てる（1920x1080・24fps・約10分）
  前準備：python3 yt/make_ep1_assets.py → bash yt/run_stills.sh（止め絵）→ python3 yt/ep1_voice.py（声）
  python3 yt/make_ep1.py --timeline        … 秒を決めて yt/ep1_timeline.json と チャプターを書く
  python3 yt/make_ep1.py --audio           … 声＋効果音＋BGM → yt/ep1_audio.wav（-14 LUFS は書き出し時に合わせる）
  python3 yt/make_ep1.py --frames 0,30     … 指定秒の絵だけを yt/check_ep1/ に書く（確認用）
  python3 yt/make_ep1.py                    … 全部 → yt/kb_yt_ep1.mp4
  漫画動画の形：止め絵のコマ＋カメラのゆっくりした寄り引き＋吹き出し＋効果線＋格ゲーUI（HP・技名・HIT・K.O.）
"""
import os, sys, json, math, wave, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
from ep1_script import PANELS

W, H, FPS, SR = 1920, 1080, 24, 48000
STILLS = os.path.join(HERE, os.environ.get("STILLS", "stills_ep1"))
VOICE = os.path.join(HERE, "voice_ep1")
OUTMP4 = os.path.join(HERE, "kb_yt_ep1.mp4")
FONT_B = os.path.join(HERE, "fonts", "MPLUSRounded1c-ExtraBold.ttf")
FONT_M = os.path.join(HERE, "fonts", "MPLUSRounded1c-Bold.ttf")
FONT_D = os.path.join(HERE, "fonts", "DelaGothicOne-Regular.ttf")
_FC = {}
def font(path, size):
    k = (path, size)
    if k not in _FC: _FC[k] = ImageFont.truetype(path, size)
    return _FC[k]
INK = (25, 22, 28)

# ================================================================ タイムライン
GAP = 0.45
def timeline():
    idx = json.load(open(os.path.join(VOICE, "index.json")))
    t = 0.0; k = 0; out = []
    for pi, p in enumerate(PANELS):
        st = t; t += p["pre"]; ls = []
        for li, l in enumerate(p["lines"]):
            v = idx["%03d" % k]; k += 1
            dur = v["dur"] if v["dur"] > 0 else 1.2
            n = len(l["sub"].replace("\n", ""))
            read = max(dur + 0.25, n / 9.0)                      # 字を読み切れる長さ
            ls.append(dict(k="%03d" % (k - 1), t0=round(t, 3), t1=round(t + dur, 3), show=round(t + read, 3), who=l["who"],
                           sub=l["sub"], style=l["style"], voiced=v["dur"] > 0))
            g = l["gap"] if l["gap"] is not None else GAP
            t = t + max(dur + g, read * 0.85 if li < len(p["lines"]) - 1 else dur)
        end = max(t + p["hold"], st + p["minlen"], max([x["show"] for x in ls] + [0]))
        t = end
        out.append(dict(i=pi, t0=round(st, 3), t1=round(end, 3), lines=ls))
    return out

def write_timeline(tl):
    json.dump(tl, open(os.path.join(HERE, "ep1_timeline.json"), "w"), ensure_ascii=False, indent=0)
    chs = [(tl[i]["t0"], p["chapter"]) for i, p in enumerate(PANELS) if p["chapter"]]
    print("TOTAL %.1fs (%d:%04.1f)" % (tl[-1]["t1"], tl[-1]["t1"] // 60, tl[-1]["t1"] % 60))
    for t, c in chs: print("CHAPTER %d:%02d %s" % (int(t) // 60, int(t) % 60, c))

# ================================================================ 止め絵の読みこみ（ブルーム・シャープ・ビネット：post_kb6 と同じ処理）
def blur_np(a, r):
    im = Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(r)), np.float32) / 255
_VIG = None
def post(im):
    global _VIG
    a = np.asarray(im.convert("RGB"), np.float32) / 255
    lum = a @ np.array([0.2126, 0.7152, 0.0722], np.float32)
    hi = a * np.clip((lum[..., None] - 0.93) / 0.07, 0, 1) ** 2
    small = np.asarray(Image.fromarray((hi * 255).astype(np.uint8)).resize((W // 4, H // 4), Image.BILINEAR), np.float32) / 255
    bl = np.asarray(Image.fromarray((np.clip(blur_np(small, 3) * 0.6 + blur_np(small, 12) * 0.9, 0, 1) * 255).astype(np.uint8)).resize((W, H), Image.BILINEAR), np.float32) / 255
    a = a + bl * 0.35
    a = a + (a - blur_np(a, 1.4)) * 0.45
    if _VIG is None:
        yy, xx = np.mgrid[0:H, 0:W]; d2 = ((xx - W / 2) / (W * 0.75)) ** 2 + ((yy - H / 2) / (H * 0.75)) ** 2
        _VIG = (1 - 0.18 * np.clip(d2, 0, 1))[..., None].astype(np.float32)
    a = a * _VIG
    return Image.fromarray((np.clip(a, 0, 1) * 255 + 0.5).astype(np.uint8))
_SC = {}
def still(name):
    if name not in _SC:
        pp = os.path.join(STILLS, name + "_post.jpg")
        src = os.path.join(STILLS, name + ".png")
        if os.path.exists(pp) and os.path.getmtime(pp) >= os.path.getmtime(src): im = Image.open(pp).convert("RGB")
        else:
            im = Image.open(src).convert("RGB")
            if im.size != (W, H): im = im.resize((W, H), Image.LANCZOS)
            im = post(im); im.save(pp, quality=95)
        mp = os.path.join(STILLS, name + ".json")
        _SC[name] = (im, json.load(open(mp)) if os.path.exists(mp) else {"chars": {}})
    return _SC[name]

# ================================================================ 文字・吹き出し
def text_size(txt, f, spacing=8):
    d = ImageDraw.Draw(Image.new("L", (8, 8)))
    b = d.multiline_textbbox((0, 0), txt, font=f, spacing=spacing, align="center")
    return int(math.ceil(b[2] - b[0])), int(math.ceil(b[3] - b[1])), b
def outlined(d, xy, txt, f, fill, stroke, sw, anchor="mm", spacing=8, align="center"):
    d.multiline_text(xy, txt, font=f, fill=fill, stroke_width=sw, stroke_fill=stroke, anchor=anchor, spacing=spacing, align=align)

def bubble(sub, who, style, tail=None):
    """吹き出しの画像（RGBA）と、しっぽの付け根からの相対位置。tail=(dx,dy) 吹き出しの中心から話し手への向き"""
    shout = style == "shout"; small = style == "small"
    f = font(FONT_D, 54) if shout and who == "binbo" else font(FONT_B, 40 if small else (56 if shout else 52))
    tw, th, bb = text_size(sub, f, 10)
    if who == "nare":                                                     # 心の声：黒い四角（語り）
        pw, ph = tw + 70, th + 56
        im = Image.new("RGBA", (pw + 16, ph + 16), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((8, 8, pw + 8, ph + 8), 10, fill=(14, 16, 30, 230), outline=(240, 240, 255, 255), width=4)
        d.multiline_text((pw / 2 + 8, ph / 2 + 8), sub, font=font(FONT_B, 46), fill=(255, 255, 255), anchor="mm", spacing=10, align="center")
        return im
    ex = 1.42 if not shout else 1.55
    bw, bh = int(tw * ex + 60), int(th * 1.6 + 80)
    pad = 90
    im = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = im.width / 2, im.height / 2
    fill = {"tomei": (232, 244, 255, 255), "binbo": (255, 255, 255, 255)}.get(who, (255, 255, 255, 255))
    line = {"binbo": (60, 30, 80, 255)}.get(who, (INK + (255,)))
    if tail is not None:                                                  # しっぽ
        dx, dy = tail; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        tip = (cx + dx * (bw / 2 + 70), cy + dy * (bh / 2 + 62))
        px, py = -dy, dx
        base = (cx + dx * bw * 0.3, cy + dy * bh * 0.3)
        pts = [(base[0] + px * 34, base[1] + py * 34), tip, (base[0] - px * 34, base[1] - py * 34)]
        d.polygon(pts, fill=fill, outline=line)
        d.line([pts[0], tip, pts[2]], fill=line, width=7)
    if shout:                                                             # ギザギザ（さけび）
        pts = []; n = 26
        for i in range(n * 2):
            a = math.pi * i / n; r = 1.0 if i % 2 == 0 else 0.8
            pts.append((cx + math.cos(a) * bw / 2 * r * 1.04, cy + math.sin(a) * bh / 2 * r * 1.06))
        d.polygon(pts, fill=fill, outline=line); d.line(pts + [pts[0]], fill=line, width=7, joint="curve")
    else:
        d.ellipse((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), fill=fill, outline=line, width=7)
        if who == "tomei" or small:                                       # 透明人間・小さい声：内側に点線
            for a in range(0, 360, 12):
                r = math.radians(a)
                x0, y0 = cx + math.cos(r) * (bw / 2 - 14), cy + math.sin(r) * (bh / 2 - 14)
                d.ellipse((x0 - 3, y0 - 3, x0 + 3, y0 + 3), fill=(150, 180, 215, 255))
    if tail is not None:                                                  # しっぽの付け根の線を消す
        dx, dy = tail; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n; px, py = -dy, dx
        base = (cx + dx * bw * 0.47, cy + dy * bh * 0.47)
        d.polygon([(base[0] + px * 27, base[1] + py * 27), (base[0] + dx * 22, base[1] + dy * 22), (base[0] - px * 27, base[1] - py * 27),
                   (base[0] - dx * 30, base[1] - dy * 30)], fill=fill)
    col = {"binbo": (70, 20, 60), "tomei": (40, 70, 120), "shin": (20, 40, 90)}.get(who, INK)
    d.multiline_text((cx, cy), sub, font=f, fill=col, anchor="mm", spacing=10, align="center")
    return im

def place_bubble(img, head, hud):
    """話し手の頭の画面位置 head=(x,y px) か None。吹き出しの左上を返す"""
    bw, bh = img.size
    top = 175 if hud else 20; bottom = H - 20
    if head is None:
        return (W - bw) // 2, H - bh - 20
    hx, hy = head
    side = 1 if hx < W * 0.5 else -1
    x = hx + side * (250 + bw * 0.5) - bw / 2          # 顔にかからないよう、頭の横に少しはなして置く
    y = hy - 170 - bh / 2
    x = min(max(x, 10), W - bw - 10); y = min(max(y, top), bottom - bh)
    return int(x), int(y)

# ================================================================ カード（タイトル・フック・マニュアル・エンド）
SERIES = "深夜2時のコンビニ ―異形接客マニュアル―"
EP_TITLE = "お客様は、神様ですか？"
def dark_bg(name, k=0.35, blur=8):
    im, _ = still(name)
    im = im.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(Image.new("RGB", (W, H), (8, 8, 18)), im, k)

def card(kind):
    if kind == "hook":
        im = dark_bg("s_hook_slam", 0.33); d = ImageDraw.Draw(im)
        outlined(d, (W / 2, 250), "深夜2時のコンビニに来た", font(FONT_B, 64), (255, 255, 255), (0, 0, 0), 6)
        outlined(d, (W / 2, 400), "自称・神様のカスハラ客", font(FONT_D, 116), (255, 225, 90), (70, 10, 40), 12)
        outlined(d, (W / 2, 540), "― 淡々とした先輩店員が、4回 K.O. するまで ―", font(FONT_B, 54), (210, 230, 255), (0, 0, 0), 6)
        return im
    if kind == "title":
        im = dark_bg("s_store_wide", 0.45, 3); d = ImageDraw.Draw(im)
        d.rectangle((0, 330, W, 760), fill=(10, 12, 28))
        d.rectangle((0, 330, W, 342), fill=(46, 160, 90)); d.rectangle((0, 748, W, 760), fill=(46, 160, 90))
        outlined(d, (W / 2, 430), SERIES, font(FONT_B, 70), (255, 255, 255), (0, 0, 0), 4)
        outlined(d, (W / 2, 520), "長編　第1話", font(FONT_B, 46), (140, 230, 170), (0, 0, 0), 3)
        outlined(d, (W / 2, 640), EP_TITLE, font(FONT_D, 110), (255, 235, 120), (60, 10, 30), 10)
        return im
    if kind == "small":
        return Image.new("RGB", (W, H), (6, 6, 12))
    if kind == "manual0":
        im = dark_bg("s_rei_manual_out", 0.3, 6); d = ImageDraw.Draw(im)
        x0, y0, x1, y1 = 330, 70, 1590, 1010
        d.rectangle((x0 + 16, y0 + 16, x1 + 16, y1 + 16), fill=(0, 0, 0))
        d.rectangle((x0, y0, x1, y1), fill=(250, 246, 232), outline=(40, 40, 40), width=6)
        d.rectangle((x0, y0, x1, y0 + 150), fill=(36, 128, 76))
        outlined(d, ((x0 + x1) / 2, y0 + 75), "異形接客マニュアル　其の零", font(FONT_B, 70), (255, 255, 255), (20, 60, 30), 3)
        d.text(((x0 + x1) / 2, y0 + 260), "お客様は、神様ではない。", font=font(FONT_D, 92), fill=(30, 25, 25), anchor="mm")
        d.multiline_text(((x0 + x1) / 2, y0 + 520), "人も、異形も、見えない方も、\nみな、ひとしく\n「お客様」である。", font=font(FONT_B, 70),
                         fill=(40, 35, 35), anchor="mm", spacing=26, align="center")
        d.text((x1 - 40, y1 - 50), "― 其の一よりも、前のページ", font=font(FONT_M, 36), fill=(120, 110, 100), anchor="rm")
        return im
    if kind == "end":
        im, _ = still("s_endcard"); im = Image.blend(Image.new("RGB", (W, H), (8, 8, 18)), im, 0.55); d = ImageDraw.Draw(im)
        outlined(d, (W / 2, 90), "深夜は、よくあること", font(FONT_B, 60), (255, 255, 255), (0, 0, 0), 5)
        d.rounded_rectangle((70, 190, 980, 1000), 24, fill=(10, 12, 26), outline=(60, 170, 100), width=5)
        d.text((525, 260), "今夜の 接客技", font=font(FONT_B, 54), fill=(150, 240, 180), anchor="mm")
        moves = ["最後尾のご案内", "セルフお供え", "通常営業", "業務外のお断り", "口コミへの御礼", "奥義　順番のご案内"]
        for k, m in enumerate(moves):
            d.text((150, 350 + k * 78), "%d. %s" % (k + 1, m), font=font(FONT_B, 48), fill=(255, 255, 255), anchor="lm")
        d.text((525, 860), "毎晩の短い話は、", font=font(FONT_B, 44), fill=(220, 220, 240), anchor="mm")
        d.text((525, 930), "ショート ／ Instagram リールで", font=font(FONT_B, 50), fill=(255, 225, 90), anchor="mm")
        return im
    raise ValueError(kind)

def vs_card(a, b):
    ia, _ = still(a); ib, _ = still(b)
    im = Image.new("RGB", (W, H)); im.paste(ia.crop((400, 0, 1360, 1080)), (0, 0)); im.paste(ib.crop((560, 0, 1520, 1080)), (960, 0))
    d = ImageDraw.Draw(im)
    d.polygon([(900, 0), (1020, 0), (1020, H), (900, H)], fill=(10, 10, 16))
    d.polygon([(930, 0), (990, 0), (990, H), (930, H)], fill=(255, 210, 60))
    return im

# ================================================================ 効果（集中線・スピード線・どんより・やさしい光・キラキラ）
def focus_lines(seed, cx=W / 2, cy=H * 0.45, n=150, inner=0.36):
    rng = np.random.default_rng(seed)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im); R = math.hypot(W, H)
    for k in range(n):
        a = rng.uniform(0, 2 * math.pi); w = rng.uniform(0.002, 0.008); r0 = R * rng.uniform(inner, inner + 0.15) * 0.62
        d.polygon([(cx + math.cos(a) * r0, cy + math.sin(a) * r0), (cx + math.cos(a - w) * R, cy + math.sin(a - w) * R),
                   (cx + math.cos(a + w) * R, cy + math.sin(a + w) * R)], fill=255)
    L = im.filter(ImageFilter.GaussianBlur(0.8))
    out = Image.new("RGBA", (W, H), (10, 8, 14, 0)); out.putalpha(L.point(lambda v: int(v * 0.85))); return out
def speed_lines(seed, n=60):
    rng = np.random.default_rng(seed)
    im = Image.new("L", (W, H), 0); d = ImageDraw.Draw(im)
    for k in range(n):
        y = rng.uniform(0, H); x = rng.uniform(-200, W); ln = rng.uniform(300, 900); w = rng.uniform(2, 7)
        d.rectangle((x, y, x + ln, y + w), fill=int(rng.uniform(120, 255)))
    L = im.filter(ImageFilter.GaussianBlur(1.5))
    out = Image.new("RGBA", (W, H), (255, 255, 255, 0)); out.putalpha(L.point(lambda v: int(v * 0.6))); return out
def radial(col, a_center, a_edge, rx=0.75, ry=0.75):
    yy, xx = np.mgrid[0:H, 0:W]; d2 = np.clip(((xx - W / 2) / (W * rx)) ** 2 + ((yy - H / 2) / (H * ry)) ** 2, 0, 1)
    al = (a_center + (a_edge - a_center) * d2) * 255
    arr = np.zeros((H, W, 4), np.uint8); arr[..., :3] = col; arr[..., 3] = al.astype(np.uint8)
    return Image.fromarray(arr, "RGBA")
FX = {}
def fx_layers():
    if FX: return FX
    FX["shuchu"] = [focus_lines(s) for s in (1, 2, 3)]
    FX["speed"] = [speed_lines(s) for s in (4, 5, 6)]
    FX["gloom"] = radial((40, 10, 60), 0.18, 0.62)
    FX["soft"] = radial((255, 200, 140), 0.06, 0.3, 0.6, 0.6)
    st = Image.new("RGBA", (64, 64), (0, 0, 0, 0)); d = ImageDraw.Draw(st)
    d.polygon([(32, 0), (37, 27), (64, 32), (37, 37), (32, 64), (27, 37), (0, 32), (27, 27)], fill=(255, 250, 210, 255))
    FX["star"] = st
    return FX

# ================================================================ 格ゲーUI
NAMES = {"binbo": "自称・神様", "rei": "レイ"}
def hp_state(ui_events, t):
    """t 秒時点の HP（ROUND ごとに 100 にもどる）"""
    hp = {"binbo": 100.0, "rei": 100.0}; lagged = {"binbo": 100.0, "rei": 100.0}
    for e in ui_events:
        if e["t"] > t: break
        if e["kind"] == "round": hp = {"binbo": 100.0, "rei": 100.0}; lagged = dict(hp)
        if e["kind"] == "hit":
            u = min(1.0, (t - e["t"]) / 0.25)
            prev = hp[e["target"]]; hp[e["target"]] = max(0.0, prev - e["dmg"])
            lagged[e["target"]] = prev + (hp[e["target"]] - prev) * u
    return lagged
def draw_hud(fr, ui_events, t, round_label):
    d = ImageDraw.Draw(fr, "RGBA")
    hp = hp_state(ui_events, t)
    for side, x0, x1, col in (("binbo", 60, 860, (170, 110, 230)), ("rei", 1060, 1860, (90, 210, 130))):
        v = hp[side] / 100.0
        d.polygon([(x0 - 8, 42), (x1 + 8, 42), (x1 - 6, 98), (x0 - 22, 98)], fill=(10, 10, 16, 230))
        low = v <= 0.35 and int(t * 6) % 2
        c = (235, 60, 60) if low else col
        if side == "binbo": d.polygon([(x1 - (x1 - x0) * v, 50), (x1, 50), (x1 - 12, 90), (x1 - (x1 - x0) * v - 12, 90)], fill=c)
        else: d.polygon([(x0, 50), (x0 + (x1 - x0) * v, 50), (x0 + (x1 - x0) * v - 12, 90), (x0 - 12, 90)], fill=c)
        nm = NAMES[side]
        outlined(d, ((x0 + 10) if side == "binbo" else (x1 - 10), 128), nm, font(FONT_B, 40), (255, 255, 255), (0, 0, 0), 4, anchor="lm" if side == "binbo" else "rm")
    d.ellipse((W / 2 - 52, 22, W / 2 + 52, 126), fill=(10, 10, 16, 235), outline=(255, 210, 60, 255), width=4)
    outlined(d, (W / 2, 74), round_label, font(FONT_D, 38 if len(round_label) <= 2 else 26), (255, 210, 60), (0, 0, 0), 3)

def pop_scale(u, peak=1.35):
    return peak - (peak - 1.0) * min(1.0, u / 0.14) if u < 0.14 else 1.0
def paste_scaled(fr, im, cx, cy, s, alpha=1.0):
    if s != 1.0: im = im.resize((max(1, int(im.width * s)), max(1, int(im.height * s))), Image.BILINEAR)
    if alpha < 1.0:
        a = im.getchannel("A").point(lambda v: int(v * alpha)); im = im.copy(); im.putalpha(a)
    fr.alpha_composite(im, (int(cx - im.width / 2), int(cy - im.height / 2)))
_TXT = {}
def text_img(txt, f, fill, stroke, sw, rot=0):
    k = (txt, f.path, f.size, fill, stroke, sw, rot)
    if k not in _TXT:
        tw, th, bb = text_size(txt, f)
        im = Image.new("RGBA", (tw + sw * 2 + 40, th + sw * 2 + 40), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        outlined(d, (im.width / 2, im.height / 2), txt, f, fill, stroke, sw)
        if rot: im = im.rotate(rot, expand=True, resample=Image.BICUBIC)
        _TXT[k] = im
    return _TXT[k]
def banner(side, small, name):
    f = font(FONT_B, 34); fb = font(FONT_D, 64 if len(name) <= 7 else 52)
    tw = text_size(name, fb)[0]; w = max(560, tw + 120); h = 150
    im = Image.new("RGBA", (w + 40, h), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    col = (20, 70, 40, 235) if side == "rei" else (60, 20, 70, 235)
    d.polygon([(30, 0), (w + 40, 0), (w + 10, h), (0, h)], fill=col)
    d.polygon([(30, 0), (w + 40, 0), (w + 36, 12), (26, 12)], fill=(255, 210, 60, 255))
    d.text((60, 40), small, font=f, fill=(255, 255, 255), anchor="lm")
    outlined(d, (60, 100), name, fb, (255, 225, 120) if side == "rei" else (230, 190, 255), (0, 0, 0), 5, anchor="lm")
    return im
def inset(kind):
    if kind in ("manual1", "manual0"):
        im = Image.new("RGBA", (700, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle((12, 12, 699, 429), fill=(0, 0, 0, 255)); d.rectangle((0, 0, 686, 416), fill=(250, 246, 232, 255), outline=(30, 30, 30, 255), width=6)
        d.rectangle((0, 0, 686, 90), fill=(36, 128, 76, 255))
        d.text((343, 46), "異形接客マニュアル　" + ("其の一" if kind == "manual1" else "其の零"), font=font(FONT_B, 44), fill=(255, 255, 255), anchor="mm")
        body = "お客様を、\n見た目で判断しない。" if kind == "manual1" else "（其の一よりも、\n前のページがある）"
        d.multiline_text((343, 250), body, font=font(FONT_B, 58), fill=(35, 30, 30), anchor="mm", spacing=18, align="center")
        return im
    if kind == "register0":
        im = Image.new("RGBA", (620, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 619, 339), 22, fill=(30, 32, 38, 255), outline=(10, 10, 10, 255), width=6)
        d.rectangle((40, 40, 580, 300), fill=(60, 20, 80, 255))
        d.text((80, 100), "合計", font=font(FONT_B, 52), fill=(220, 200, 255), anchor="lm")
        d.text((560, 210), "¥0", font=font(FONT_D, 130), fill=(255, 120, 200), anchor="rm")
        return im
    raise ValueError(kind)

# ================================================================ 1コマを組み立てる準備（コマごとの吹き出し・UI）
def build_plan(tl):
    plan = []; ui_all = []; hud_on = False; round_label = ""
    for p, seg in zip(PANELS, tl):
        lines = seg["lines"]
        def at(a, off): return (seg["t0"] + p["pre"] if a < 0 else lines[a]["t0"]) + off
        evs = []
        for u in p["ui"]:
            kind = u[0]; t = at(u[1], u[2]); e = dict(kind=kind, t=t)
            if kind == "move": e.update(side=u[3], small=u[4], name=u[5])
            elif kind == "hit": e.update(target=u[3], dmg=u[4], label=u[5])
            elif kind == "round": e.update(text=u[3])
            elif kind == "ko": e.update(text=u[3])
            elif kind == "note": e.update(text=u[3])
            elif kind == "hud": e.update(on=u[3])
            elif kind == "insert": e.update(name=u[3])
            evs.append(e)
        evs.sort(key=lambda e: e["t"])
        ui_all += evs
        plan.append(dict(p=p, seg=seg, evs=evs))
    ui_all.sort(key=lambda e: e["t"])
    return plan, ui_all

def hud_at(ui_all, t):
    on, lab = False, ""
    for e in ui_all:
        if e["t"] > t: break
        if e["kind"] == "hud": on = e["on"]
        if e["kind"] == "round": on = True; lab = {"ROUND 1": "R1", "ROUND 2": "R2", "ROUND 3": "R3", "FINAL ROUND": "FINAL"}[e["text"]]
    return on, lab

def cam_rect(mode, u, tsec, focus):
    """カメラ：(倍率, 中心x, 中心y)"""
    fx, fy = focus
    def toward(z, k): return (W / 2 + (fx - W / 2) * k, H / 2 + (fy - H / 2) * k)
    e = u * u * (3 - 2 * u)
    if mode == "in": z = 1.0 + 0.065 * e; c = toward(z, 0.35 * e)
    elif mode == "in_slow": z = 1.0 + 0.035 * e; c = toward(z, 0.25 * e)
    elif mode == "out": z = 1.075 - 0.075 * e; c = toward(z, 0.3 * (1 - e))
    elif mode == "pan_r": z = 1.09; c = (W / 2 - 70 + 140 * e, H / 2)
    elif mode == "pan_l": z = 1.09; c = (W / 2 + 70 - 140 * e, H / 2)
    elif mode == "up": z = 1.09; c = (W / 2, H / 2 + 40 - 80 * e)
    elif mode == "down": z = 1.09; c = (W / 2, H / 2 - 40 + 80 * e)
    elif mode == "zoom_fast":
        q = min(1.0, tsec / 0.28); q = 1 - (1 - q) ** 3; z = 1.0 + 0.11 * q + 0.015 * e; c = toward(z, 0.45 * q)
    elif mode in ("shake", "shake_in"):
        z = 1.03 + (0.04 * e if mode == "shake_in" else 0.0); c = toward(z, 0.2)
        a = 16 * max(0.0, 1 - tsec / 0.45)
        c = (c[0] + a * math.sin(tsec * 91), c[1] + a * math.cos(tsec * 77))
    else: z = 1.0 + 0.012 * e; c = (W / 2, H / 2)
    hw, hh = W / (2 * z), H / (2 * z)
    cx = min(max(c[0], hw), W - hw); cy = min(max(c[1], hh), H - hh)
    return z, cx, cy

class Panel:
    def __init__(self, item, ui_all):
        self.p = item["p"]; self.seg = item["seg"]; self.evs = item["evs"]; self.ui_all = ui_all
        sh = self.p["shot"]
        if self.p["card"] is not None: self.base = card(self.p["card"]["kind"]); self.meta = {"chars": {}}
        elif isinstance(sh, tuple): self.base = vs_card(*sh); self.meta = {"chars": {}}
        else: self.base, self.meta = still(sh)
        ls = self.seg["lines"]
        sp = ls[0]["who"] if ls else None
        ch = self.meta["chars"].get(sp) if sp else None
        self.focus = (ch["x"] * W, ch["y"] * H) if ch and 0 < ch["x"] < 1 and 0 < ch["y"] < 1 else (W / 2, H * 0.45)
        self.bubbles = []
        hud, _ = hud_at(ui_all, self.seg["t0"] + 0.01)
        for k, l in enumerate(ls):
            if not l["voiced"] and not l["sub"].strip("…"): continue
            t_end = ls[k + 1]["t0"] if k + 1 < len(ls) else self.seg["t1"]
            if self.p["card"] is not None and self.p["card"]["kind"] in ("hook", "manual0", "end"):
                img = bubble(l["sub"], "nare" if l["who"] == "nare" else l["who"], l["style"])
                if self.p["card"]["kind"] == "hook": pos = ((W - img.width) // 2, 720)
                elif self.p["card"]["kind"] == "end": pos = (1010 + (880 - img.width) // 2, 520)
                else: pos = ((W - img.width) // 2, H - img.height - 6)
                self.bubbles.append((l["t0"] - 0.05, t_end, img, pos)); continue
            if l["who"] == "nare":
                img = bubble(l["sub"], "nare", l["style"])
                pos = (40, 170 if hud else 36)
                self.bubbles.append((l["t0"] - 0.05, t_end, img, pos)); continue
            ch = self.meta["chars"].get(l["who"])
            z, cx, cy = cam_rect(self.p["cam"], 0.0, 0.0, self.focus)
            head = None
            if ch and -0.05 < ch["x"] < 1.05 and -0.05 < ch["y"] < 1.05 and ch["z"] > 0:
                head = ((ch["x"] * W - cx) * z + W / 2, (ch["y"] * H - cy) * z + H / 2)
            tmp = bubble(l["sub"], l["who"], l["style"])
            pos = place_bubble(tmp, head, hud)
            if head is not None:
                bc = (pos[0] + tmp.width / 2, pos[1] + tmp.height / 2)
                img = bubble(l["sub"], l["who"], l["style"], (head[0] - bc[0], head[1] - bc[1]))
            else: img = tmp
            self.bubbles.append((l["t0"] - 0.05, t_end, img, pos))
        self.seed = self.seg["i"]
    def render(self, t):
        p = self.p; t0 = self.seg["t0"]; dur = self.seg["t1"] - t0
        u = (t - t0) / max(dur, 1e-3); tsec = t - t0
        z, cx, cy = cam_rect(p["cam"], u, tsec, self.focus)
        # 当たったときの小さな揺れ
        for e in self.evs:
            if e["kind"] in ("hit", "ko") and 0 <= t - e["t"] < 0.3:
                a = (12 if e["kind"] == "hit" else 26) * (1 - (t - e["t"]) / 0.3); cx += a * math.sin(t * 97); cy += a * math.cos(t * 83)
        fr = self.base.transform((W, H), Image.AFFINE, (1 / z, 0, cx - W / (2 * z), 0, 1 / z, cy - H / (2 * z)), resample=Image.BILINEAR).convert("RGBA")
        L = fx_layers(); boil = int(t * 12) % 3
        if "flicker" in p["fx"] and random.Random(int(t * 12)).random() < 0.35:
            fr = Image.blend(fr, Image.new("RGBA", (W, H), (0, 0, 0, 255)), 0.45)
        if "gloom" in p["fx"]: fr.alpha_composite(L["gloom"])
        if "soft" in p["fx"]: fr.alpha_composite(L["soft"])
        if "shuchu" in p["fx"] and tsec < max(1.6, dur * 0.6): fr.alpha_composite(L["shuchu"][boil])
        if "speed" in p["fx"] and tsec < 1.2: fr.alpha_composite(L["speed"][boil])
        if "sparkle" in p["fx"]:
            rng = random.Random(self.seed)
            for k in range(14):
                x, y, ph = rng.uniform(80, W - 80), rng.uniform(60, H - 60), rng.uniform(0, 6.28)
                s = 0.4 + 0.6 * max(0.0, math.sin(t * 5 + ph))
                if s > 0.45: paste_scaled(fr, L["star"], x, y, s)
        # 差しこみのコマ（マニュアル・レジ）
        for e in self.evs:
            if e["kind"] == "insert" and t >= e["t"]:
                im = inset(e["name"]); v = min(1.0, (t - e["t"]) / 0.18)
                paste_scaled(fr, im, W - im.width / 2 - 60 + (1 - v) * 500, H / 2 + 40, 1.0)
        # 吹き出し
        for a, b, img, pos in self.bubbles:
            if a <= t < b:
                s = pop_scale(t - a, 1.12)
                paste_scaled(fr, img, pos[0] + img.width / 2, pos[1] + img.height / 2, s)
        # 格ゲーUI
        on, lab = hud_at(self.ui_all, t)
        if on: draw_hud(fr, self.ui_all, t, lab)
        for e in self.evs:
            dt = t - e["t"]
            if dt < 0: continue
            k = e["kind"]
            if k == "round":
                if dt < 1.0: paste_scaled(fr, text_img(e["text"], font(FONT_D, 120), (255, 255, 255), (0, 0, 0), 10), W / 2, H / 2, pop_scale(dt))
                elif dt < 1.9: paste_scaled(fr, text_img("FIGHT!", font(FONT_D, 190), (255, 200, 40), (90, 0, 0), 14, 6), W / 2, H / 2, pop_scale(dt - 1.0, 1.6), max(0.0, min(1.0, (1.9 - dt) / 0.2)))
            elif k == "move" and dt < 2.4:
                im = banner(e["side"], e["small"], e["name"]); v = min(1.0, dt / 0.15)
                if e["side"] == "rei": x = 40 + im.width / 2 - (1 - v) * 900
                else: x = W - 40 - im.width / 2 + (1 - v) * 900
                paste_scaled(fr, im, x, 905, 1.0, min(1.0, (2.4 - dt) / 0.2))
            elif k == "hit" and dt < 0.9:
                if dt < 0.12: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - dt / 0.12)))))
                tx = 460 if e["target"] == "binbo" else 1460
                paste_scaled(fr, text_img("-%d" % e["dmg"], font(FONT_D, 64), (255, 80, 80), (0, 0, 0), 6), tx, 190 - dt * 60, 1.0, min(1.0, (0.9 - dt) / 0.3))
                if e["label"]: paste_scaled(fr, text_img(e["label"], font(FONT_D, 96), (255, 230, 60), (120, 20, 0), 8, -6), W * 0.5, 300, pop_scale(dt, 1.5), min(1.0, (0.9 - dt) / 0.25))
            elif k == "miss" and dt < 1.1:
                paste_scaled(fr, text_img("MISS", font(FONT_D, 150), (200, 200, 210), (30, 30, 40), 10, 5), W * 0.5, H * 0.42, pop_scale(dt), min(1.0, (1.1 - dt) / 0.25))
            elif k == "ko" and dt < 1.6:
                if dt < 0.15: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - dt / 0.15)))))
                paste_scaled(fr, text_img(e["text"], font(FONT_D, 300), (235, 40, 40), (255, 255, 255), 16, 8), W / 2, H * 0.48, pop_scale(dt, 1.8), min(1.0, (1.6 - dt) / 0.25))
            elif k == "note" and dt < 2.6:
                im = text_img(e["text"], font(FONT_B, 46), (20, 20, 20), (255, 225, 60), 0)
                bg = Image.new("RGBA", (im.width + 20, im.height), (255, 225, 60, 240)); bg.alpha_composite(im, (10, 0))
                paste_scaled(fr, bg, W / 2, H - 70, pop_scale(dt, 1.15), min(1.0, (2.6 - dt) / 0.2))
            elif k == "next":
                d = ImageDraw.Draw(fr, "RGBA")
                d.rectangle((0, 0, W, 300), fill=(0, 0, 0, 170))
                if dt > 0.2: outlined(d, (W / 2, 95), "次の夜――", font(FONT_B, 72), (255, 225, 140), (0, 0, 0), 5)
                if dt > 0.7: outlined(d, (W / 2, 200), "天井に、頭がとどく客が来る", font(FONT_D, 92), (255, 255, 255), (40, 0, 30), 8)
                if dt > 1.6:
                    d.rectangle((0, H - 170, W, H), fill=(0, 0, 0, 170))
                    outlined(d, (W / 2, H - 85), "次の客は、だれ？　コメントで予想してください", font(FONT_B, 56), (120, 230, 255), (0, 0, 0), 5)
        if p["card"] is not None and p["card"]["kind"] == "small":
            d = ImageDraw.Draw(fr); outlined(d, (W / 2, H / 2), p["card"]["text"], font(FONT_B, 72), (230, 230, 240), (0, 0, 0), 2)
        if self.seg["i"] == 0 and tsec < 0.0: pass
        return fr.convert("RGB")

# ================================================================ 音
def load_wav(path):
    with wave.open(path) as w:
        x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768.0
    return x

def build_audio(tl, plan, ui_all):
    import make_reel as R, s_bgm as B, s_hit as K, s_sfx as X, make_reel_kb11 as K11, kb_brand
    DUR = tl[-1]["t1"] + 0.5
    n = int(DUR * SR) + SR
    VOX = np.zeros((n, 2), np.float32); FXM = np.zeros((n, 2), np.float32); POST = np.zeros((n, 2), np.float32)
    def put(buf, sig, t, gain=1.0, pan=0.0):
        i = int(max(t, 0) * SR)
        if i >= len(buf): return
        sig = np.asarray(sig, np.float64)[: len(buf) - i]
        l, r = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
        buf[i:i + len(sig), 0] += sig * gain * l * 1.414; buf[i:i + len(sig), 1] += sig * gain * r * 1.414
    # 声
    for seg in tl:
        for l in seg["lines"]:
            if not l["voiced"]: continue
            x = load_wav(os.path.join(VOICE, l["k"] + ".wav"))
            pan = {"binbo": -0.12, "tomei": 0.1}.get(l["who"], 0.0)
            put(VOX, x, l["t0"], 1.0, pan)
    tag = [l for seg in tl for l in seg["lines"] if "よくあること" in l["sub"]][-1]
    TAG_END = tag["t1"] + 0.6
    # 効果音
    tone, sweep, mx = K11.tone, K11.sweep, K11.mx
    def coins(): return sum(np.concatenate([np.zeros(int(SR * 0.07 * k)), tone(2400 + 300 * (k % 3), 0.12, 0.04) * 0.4]) for k in range(6)) if False else \
        np.concatenate([np.concatenate([tone(2400 + 300 * (k % 3), 0.07, 0.03) * 0.4, np.zeros(int(SR * 0.02))]) for k in range(6)])
    def page(): return R.bp(R.noise(0.35), 1500, 6000) * np.sin(np.pi * R.tt(0.35) / 0.35) * 0.5
    def miss(): return sweep(900, 300, 0.4) * np.exp(-R.tt(0.4) / 0.25) * 0.5
    def crunch(): return R.bp(R.noise(0.25), 800, 4000) * R.dec(0.25, 0.05) * 0.6
    def wind(sec=1.6):
        tt = R.tt(sec); env = np.sin(np.pi * tt / sec)
        return R.bp(R.noise(sec), 250, 2200) * env * 0.6
    def drone(sec=3.0): return B.pad([B.nf("C2"), B.nf("C#2"), B.nf("G2")], sec, 300) * 1.4
    SFX = {"bang": lambda: mx(R.thud(0.7) * 0.9, K.hit(1.2) * 0.5), "drone": lambda: drone(3.0), "don": lambda: R.taiko() * 0.9,
           "pinpon": lambda: K11.pinpon() * 0.8, "coins": coins, "kira": lambda: K11.twinkle() * 0.7, "page": page,
           "door_bang": lambda: R.boom(1.4) * 0.9, "wind": wind, "thump": lambda: R.thud(0.5) * 0.7, "round": lambda: mx(K.whoosh(0.3) * 0.6, K.hit(1.0) * 0.5),
           "hit": lambda: K.hit(1.2) * 0.7, "ko": lambda: mx(K.hit(2.0) * 0.7, K11.bigthud() * 0.5, K11.ko_bell() * 0.4), "miss": miss, "crunch": crunch,
           "curse": lambda: X.braam(2.4, 55.0) * 0.6, "laugh_sting": lambda: X.stinger(1.2) * 0.4, "pi": lambda: K11.beep() * 0.6,
           "ding": lambda: K11.chiin() * 0.6, "swish": lambda: K.whoosh(0.3) * 0.8, "step": lambda: R.step() * 0.6,
           "chime": lambda: R.chime([B.nf("C5"), B.nf("E5"), B.nf("G5"), B.nf("C6")], 0.09, 1.2) * 0.8, "ko_bell": lambda: K11.ko_bell() * 0.5}
    for item in plan:
        p, seg = item["p"], item["seg"]; ls = seg["lines"]
        for name, a, off, gain in p["sfx"]:
            t = (seg["t0"] + p["pre"] if a < 0 else ls[a]["t0"]) + off
            put(POST if t >= TAG_END else FXM, SFX[name](), t, 0.55 * gain)
    # BGM（コマの bgm で切りかえる）
    cues = []
    for item in plan:
        if item["p"]["bgm"]: cues.append((item["seg"]["t0"], item["p"]["bgm"]))
    cues.append((DUR, "end_of"))
    def music(kind, t0, t1, buf):
        sec = t1 - t0
        if sec <= 0.05: return
        if kind in ("night", "mystery"):
            beat = 60 / 66; t = t0; k = 0
            while t < t1 - 0.2:
                if k % 4 == 0: put(buf, B.pad([B.nf("C3"), B.nf("G3"), B.nf("D#4")], min(beat * 4, t1 - t), 500), t, 0.05)
                put(buf, B.music_box(B.nf(["C5", "D#5", "G4", "F#4", "G5", "D#5", "C5", "D5"][k % 8]), 0.8), t, 0.028 if kind == "night" else 0.035)
                t += beat; k += 1
        elif kind == "title":
            put(buf, B.music_box(B.nf("G5"), 1.6), t0 + 0.1, 0.05); put(buf, B.pad([B.nf("C3"), B.nf("G3")], min(3.0, sec), 400), t0, 0.05)
        elif kind in ("battle", "final"):
            beat = 60 / (150 if kind == "battle" else 164); t = t0; k = 0
            bass = ["C3", "C3", "G#2", "A#2"] if kind == "battle" else ["D3", "D3", "A#2", "C3"]
            while t < t1 - 0.05:
                put(buf, B.chip(B.nf(bass[(k // 2) % 4]), 0.14, 0.45), t, 0.045)
                if k % 2 == 0: put(buf, R.lp(R.kick(120, 50, 0.2, 0.06), 1200), t, 0.12)
                if kind == "final" and k % 8 == 0: put(buf, B.pad([B.nf("D3"), B.nf("A3"), B.nf("F4")], min(beat * 8, t1 - t), 900), t, 0.035)
                if k % 4 == 2: put(buf, R.hp(R.noise(0.05), 5000) * R.dec(0.05, 0.01), t, 0.05)
                t += beat; k += 1
        elif kind == "villain":
            beat = 60 / 100; t = t0; k = 0
            while t < t1 - 0.05:
                if k % 2 == 0: put(buf, R.taiko(), t, 0.1)
                if k % 8 == 0: put(buf, R.pad([B.nf("C2"), B.nf("F#2")], min(beat * 8, t1 - t), 500), t, 0.08)
                t += beat; k += 1
        elif kind == "tense":
            put(buf, B.pad([B.nf("C2"), B.nf("C#2"), B.nf("G2")], sec, 300), t0, 0.07)
            t = t0
            while t < t1 - 0.3: put(buf, R.heartbeat(), t, 0.14); t += 0.9
        elif kind == "comic":
            beat = 60 / 120; t = t0; k = 0
            while t < t1 - 0.05:
                put(buf, B.chip(B.nf(["C4", "E4", "G4", "E4", "F4", "A4", "G4", "E4"][k % 8]), 0.1, 0.3), t, 0.03)
                if k % 2 == 0: put(buf, B.chip(B.nf(["C3", "F3"][(k // 8) % 2]), 0.12, 0.45), t, 0.035)
                t += beat; k += 1
        elif kind in ("warm", "end"):
            beat = 60 / 84; t = t0; k = 0
            prog = [["F2", "A3", "C4", "F4"], ["C3", "G3", "C4", "E4"], ["D2", "A3", "D4", "F4"], ["A#2", "F3", "A#3", "D4"]]
            while t < t1 - 0.1:
                ch = prog[(k // 4) % 4]
                if k % 4 == 0: put(buf, B.pad([B.nf(x) for x in ch[:3]], min(beat * 4, t1 - t), 500), t, 0.05)
                put(buf, B.music_box(B.nf(ch[1 + k % 3]) * 2, 0.6), t, 0.03)
                if k % 2 == 0: put(buf, B.piano(B.nf(ch[0]), min(1.2, t1 - t), 0.5), t, 0.035)
                t += beat; k += 1
        elif kind in ("hero", "victory"):
            beat = 60 / 96; t = t0; k = 0
            prog = [["C3", "G3", "C4", "E4"], ["A2", "E3", "A3", "C4"], ["F2", "C3", "F3", "A3"], ["G2", "D3", "G3", "B3"]]
            while t < t1 - 0.1:
                ch = prog[(k // 4) % 4]
                if k % 4 == 0: put(buf, B.strings([B.nf(x) for x in ch], min(beat * 4, t1 - t)), t, 0.05)
                put(buf, B.piano(B.nf(ch[1 + k % 3]) * 2, 0.8, 0.6), t, 0.03)
                t += beat; k += 1
    for (a, kind), (b, _) in zip(cues[:-1], cues[1:]):
        if kind in ("silence", "tagline"): continue
        fade = int(0.4 * SR)
        seg = b + 0.4 - a                                              # 区間ぶんだけの小さいバッファで作る（メモリ節約）
        tmp = np.zeros((int(seg * SR) + SR, 2), np.float32); music(kind, 0.0, seg, tmp)
        n_ = int(seg * SR); tmp = tmp[:n_]
        tmp[-fade:] *= np.linspace(1, 0, fade, dtype=np.float32)[:, None]
        dst = POST if a >= TAG_END - 0.1 else FXM
        i0 = int(a * SR); m = min(n_, len(dst) - i0)
        dst[i0:i0 + m] += tmp[:m]
    # 決め台詞の音の型（シリーズ共通：音が消える → 蛍光灯のジー → 台詞 → ピッ）
    FXM = kb_brand.tagline(FXM, SR, tag["t0"], tag["t1"])
    FXM[int(TAG_END * SR):] = 0
    mix = VOX + X.duck(FXM + POST, VOX)
    out = mix[: int(DUR * SR)]
    out[-int(0.8 * SR):] *= np.linspace(1, 0, int(0.8 * SR))[:, None] ** 1.5
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.95))) * 0.8
    wav = os.path.join(HERE, "ep1_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    print("wrote", wav, "%.1fs" % (len(out) / SR))
    return wav

# ================================================================ 映像の書き出し（4つに分けて並列）
def render_range(args):
    f0, f1, path = args
    tl = json.load(open(os.path.join(HERE, "ep1_timeline.json")))
    plan, ui_all = build_plan(tl)
    starts = [it["seg"]["t0"] for it in plan]
    cur = None; ci = -1
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        t = f / FPS
        i = max(0, np.searchsorted(starts, t, side="right") - 1)
        if i != ci: cur = Panel(plan[i], ui_all); ci = i
        ff.stdin.write(cur.render(t).tobytes())
    ff.stdin.close(); ff.wait()
    return path

def main():
    tl = timeline(); write_timeline(tl)
    if "--timeline" in sys.argv: return
    plan, ui_all = build_plan(tl)
    if "--frames" in sys.argv:
        os.makedirs(os.path.join(HERE, "check_ep1"), exist_ok=True)
        starts = [it["seg"]["t0"] for it in plan]
        for ts in sys.argv[sys.argv.index("--frames") + 1].split(","):
            t = float(ts); i = max(0, np.searchsorted(starts, t, side="right") - 1)
            Panel(plan[i], ui_all).render(t).save(os.path.join(HERE, "check_ep1", "t%07.2f.jpg" % t), quality=90)
        return
    if "--audio" in sys.argv: build_audio(tl, plan, ui_all); return
    wav = build_audio(tl, plan, ui_all)
    N = int(math.ceil(tl[-1]["t1"] * FPS))
    from multiprocessing import Pool
    k = int(os.environ.get("JOBS", "4")); step = (N + k - 1) // k
    parts = [(a, min(N, a + step), os.path.join(HERE, "part_ep1_%d.mp4" % j)) for j, a in enumerate(range(0, N, step))]
    with Pool(k) as pool: pool.map(render_range, parts)
    lst = os.path.join(HERE, "parts_ep1.txt")
    open(lst, "w").write("".join("file '%s'\n" % os.path.basename(p[2]) for p in parts))
    vid = os.path.join(HERE, "video_ep1.mp4")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "concat", "-safe", "0", "-i", lst, "-c", "copy", vid], check=True, cwd=HERE)
    # 音量：-14 LUFS（2回測って合わせる）
    meas = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"],
                          capture_output=True, text=True).stderr
    js = json.loads(meas[meas.rindex("{"):meas.rindex("}") + 1])
    ln = ("loudnorm=I=-14:TP=-1.5:LRA=11:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s:linear=true"
          % (js["input_i"], js["input_tp"], js["input_lra"], js["input_thresh"], js["target_offset"]))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", vid, "-i", wav, "-map", "0:v", "-map", "1:a", "-c:v", "copy",
                    "-af", ln + ",aresample=48000", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", "-shortest", OUTMP4], check=True)
    for p in parts: os.remove(p[2])
    os.remove(vid); os.remove(lst)
    print("wrote", OUTMP4)

if __name__ == "__main__":
    main()
