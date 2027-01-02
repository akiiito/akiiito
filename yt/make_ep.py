"""
yt/make_ep.py ― YouTube 長編を組み立てる（1920x1080・24fps・約10分）。話の番号は環境変数 EP（既定 1）
  前準備：python3 yt/make_epN_assets.py → bash yt/run_stills.sh 1.0 N（止め絵）→ EP=N python3 yt/ep_voice.py（声）
  EP=N python3 yt/make_ep.py --timeline        … 秒を決めて yt/epN_timeline.json と チャプターを書く
  EP=N python3 yt/make_ep.py --audio           … 声＋効果音＋BGM → yt/epN_audio.wav（-14 LUFS は書き出し時に合わせる）
  EP=N python3 yt/make_ep.py --frames 0,30     … 指定秒の絵だけを yt/check_epN/ に書く（確認用）
  EP=N python3 yt/make_ep.py                    … 全部 → yt/kb_yt_epN.mp4
  話ごとにちがうもの（タイトル・カードの文字・悪役・接客技・予告・差しこみのコマ）は yt/epN_script.py の META に書く
  漫画動画の形：止め絵のコマ＋カメラのゆっくりした寄り引き＋吹き出し＋効果線＋格ゲーUI（HP・技名・HIT・K.O.）
"""
import os, sys, json, math, wave, subprocess, random
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageChops, ImageOps
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
import importlib
EPN = os.environ.get("EP", "1")
SCRIPT = importlib.import_module("ep%s_script" % EPN)
PANELS = SCRIPT.PANELS; META = SCRIPT.META
ENEMY = META["enemy"]

W, H, FPS, SR = 1920, 1080, 24, 48000
STILLS = os.path.join(HERE, os.environ.get("STILLS", "stills_ep%s" % EPN))
VOICE = os.path.join(HERE, "voice_ep%s" % EPN)
OUTMP4 = os.path.join(HERE, "kb_yt_ep%s.mp4" % EPN)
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
# テンポ（2026-12-20 ユーザー指示「テンポ感も少し早くしないと伸びてない」）：META["tempo"] があれば、間を短くする。第10話までは、もとの間のまま
TEMPO = dict(gap=GAP, cps=9.0, pad=0.25, k_pre=1.0, k_hold=1.0, k_min=1.0)
TEMPO.update(META.get("tempo", {}))
def timeline():
    idx = json.load(open(os.path.join(VOICE, "index.json")))
    t = 0.0; k = 0; out = []
    for pi, p in enumerate(PANELS):
        pre = p["pre"] * TEMPO["k_pre"]; hold = p["hold"] * TEMPO["k_hold"]
        minlen = p["minlen"] if p["minlen"] >= 5.0 or p.get("card") else p["minlen"] * TEMPO["k_min"]   # エンドカード・タイトルなどは、そのまま
        st = t; t += pre; ls = []
        for li, l in enumerate(p["lines"]):
            v = idx["%03d" % k]; k += 1
            dur = v["dur"] if v["dur"] > 0 else 1.2
            n = len(l["sub"].replace("\n", ""))
            read = max(dur + TEMPO["pad"], n / TEMPO["cps"])     # 字を読み切れる長さ
            ls.append(dict(k="%03d" % (k - 1), t0=round(t, 3), t1=round(t + dur, 3), show=round(t + read, 3), who=l["who"],
                           sub=l["sub"], style=l["style"], voiced=v["dur"] > 0))
            g = l["gap"] if l["gap"] is not None else TEMPO["gap"]
            t = t + max(dur + g, read * 0.85 if li < len(p["lines"]) - 1 else dur)
        end = max(t + hold, st + minlen, max([x["show"] for x in ls] + [0]))
        t = end
        out.append(dict(i=pi, t0=round(st, 3), t1=round(end, 3), lines=ls))
    return out

def write_timeline(tl):
    json.dump(tl, open(os.path.join(HERE, "ep%s_timeline.json" % EPN), "w"), ensure_ascii=False, indent=0)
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
    f = font(FONT_D, 54) if shout and who == ENEMY else font(FONT_B, 40 if small else (56 if shout else 52))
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
    fill = {"tomei": (232, 244, 255, 255), ENEMY: (255, 255, 255, 255)}.get(who, (255, 255, 255, 255))
    line = {ENEMY: (60, 30, 80, 255)}.get(who, (INK + (255,)))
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
    col = {ENEMY: (70, 20, 60), "tomei": (40, 70, 120), "shin": (20, 40, 90)}.get(who, INK)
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
EP_TITLE = META["title"]
def dark_bg(name, k=0.35, blur=8):
    im, _ = still(name)
    im = im.filter(ImageFilter.GaussianBlur(blur))
    return Image.blend(Image.new("RGB", (W, H), (8, 8, 18)), im, k)

def card(kind):
    if kind == "hook":
        top, big, sub = META["hook"]
        im = dark_bg(META["hook_still"], 0.33); d = ImageDraw.Draw(im)
        outlined(d, (W / 2, 250), top, font(FONT_B, 64), (255, 255, 255), (0, 0, 0), 6)
        outlined(d, (W / 2, 400), big, font(FONT_D, min(116, int(1700 / max(1, len(big))))), (255, 225, 90), (70, 10, 40), 12)
        outlined(d, (W / 2, 540), sub, font(FONT_B, 54), (210, 230, 255), (0, 0, 0), 6)
        return im
    if kind == "title":
        im = dark_bg(META.get("title_still", "s_store_wide"), 0.45, 3); d = ImageDraw.Draw(im)
        d.rectangle((0, 330, W, 760), fill=(10, 12, 28))
        d.rectangle((0, 330, W, 342), fill=(46, 160, 90)); d.rectangle((0, 748, W, 760), fill=(46, 160, 90))
        outlined(d, (W / 2, 430), SERIES, font(FONT_B, 70), (255, 255, 255), (0, 0, 0), 4)
        outlined(d, (W / 2, 520), "長編　第%s話" % EPN, font(FONT_B, 46), (140, 230, 170), (0, 0, 0), 3)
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
    if kind == "end":                                               # エンディング：チャンネル登録のお願い（長編は必ず入れる・2026-12-10 ユーザー指示）
        im, _ = still("s_endcard"); im = Image.blend(Image.new("RGB", (W, H), (8, 8, 18)), im, 0.5); d = ImageDraw.Draw(im)
        d.rounded_rectangle((60, 60, 760, 1020), 24, fill=(10, 12, 26), outline=(60, 170, 100), width=5)
        d.text((410, 130), "今夜の 接客技", font=font(FONT_B, 52), fill=(150, 240, 180), anchor="mm")
        moves = META["moves"]
        for k, m in enumerate(moves):
            d.text((120, 230 + k * 74), "%d. %s" % (k + 1, m), font=font(FONT_B, 44), fill=(255, 255, 255), anchor="lm")
        d.text((410, 760), "毎晩の短い話は", font=font(FONT_B, 40), fill=(220, 220, 240), anchor="mm")
        d.text((410, 820), "ショート／Instagram で", font=font(FONT_B, 44), fill=(255, 225, 90), anchor="mm")
        d.rounded_rectangle((800, 800, 1880, 1020), 30, fill=(200, 30, 40))
        outlined(d, (1340, 910), "チャンネル登録、お願いします", font(FONT_D, 74), (255, 255, 255), (90, 0, 10), 6)
        outlined(d, (1340, 90), "深夜は、よくあること。", font(FONT_B, 52), (255, 255, 255), (0, 0, 0), 5)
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
NAMES = {ENEMY: META["enemy_name"], "rei": "レイ"}
def hp_state(ui_events, t):
    """t 秒時点の HP（ROUND ごとに 100 にもどる）"""
    hp = {ENEMY: 100.0, "rei": 100.0}; lagged = {ENEMY: 100.0, "rei": 100.0}
    for e in ui_events:
        if e["t"] > t: break
        if e["kind"] == "round": hp = {ENEMY: 100.0, "rei": 100.0}; lagged = dict(hp)
        if e["kind"] == "hit":
            u = min(1.0, (t - e["t"]) / 0.25)
            prev = hp[e["target"]]; hp[e["target"]] = max(0.0, prev - e["dmg"])
            lagged[e["target"]] = prev + (hp[e["target"]] - prev) * u
    return lagged
def draw_hud(fr, ui_events, t, round_label):
    d = ImageDraw.Draw(fr, "RGBA")
    hp = hp_state(ui_events, t)
    for side, x0, x1, col in ((ENEMY, 60, 860, (170, 110, 230)), ("rei", 1060, 1860, (90, 210, 130))):
        v = hp[side] / 100.0
        d.polygon([(x0 - 8, 42), (x1 + 8, 42), (x1 - 6, 98), (x0 - 22, 98)], fill=(10, 10, 16, 230))
        low = v <= 0.35 and int(t * 6) % 2
        c = (235, 60, 60) if low else col
        if side == ENEMY: d.polygon([(x1 - (x1 - x0) * v, 50), (x1, 50), (x1 - 12, 90), (x1 - (x1 - x0) * v - 12, 90)], fill=c)
        else: d.polygon([(x0, 50), (x0 + (x1 - x0) * v, 50), (x0 + (x1 - x0) * v - 12, 90), (x0 - 12, 90)], fill=c)
        nm = NAMES[side]
        outlined(d, ((x0 + 10) if side == ENEMY else (x1 - 10), 128), nm, font(FONT_B, 40), (255, 255, 255), (0, 0, 0), 4, anchor="lm" if side == ENEMY else "rm")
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
_INSET = {}
def inset(kind):
    """差しこみのコマ。中身は META["insets"][kind]：("paper", 見出し, 本文) / ("register", 金額) / ("phone", 見出し, [行…]) / ("monitor", 見出し, 止め絵の名前)"""
    if kind in _INSET: return _INSET[kind]
    spec = META["insets"][kind]; typ = spec[0]
    if typ == "paper":
        im = Image.new("RGBA", (700, 430), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rectangle((12, 12, 699, 429), fill=(0, 0, 0, 255)); d.rectangle((0, 0, 686, 416), fill=(250, 246, 232, 255), outline=(30, 30, 30, 255), width=6)
        d.rectangle((0, 0, 686, 90), fill=(36, 128, 76, 255))
        d.text((343, 46), spec[1], font=font(FONT_B, 44), fill=(255, 255, 255), anchor="mm")
        d.multiline_text((343, 250), spec[2], font=font(FONT_B, 58), fill=(35, 30, 30), anchor="mm", spacing=18, align="center")
    elif typ == "register":
        im = Image.new("RGBA", (620, 340), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 619, 339), 22, fill=(30, 32, 38, 255), outline=(10, 10, 10, 255), width=6)
        d.rectangle((40, 40, 580, 300), fill=(60, 20, 80, 255))
        d.text((80, 100), "合計", font=font(FONT_B, 52), fill=(220, 200, 255), anchor="lm")
        d.text((560, 210), spec[1], font=font(FONT_D, 130), fill=(255, 120, 200), anchor="rm")
    elif typ == "phone":                                            # スマホの画面（配信・お知らせ）。文字はすべて作中の架空のもの
        im = Image.new("RGBA", (470, 820), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 469, 819), 50, fill=(20, 20, 24, 255))
        d.rounded_rectangle((18, 60, 451, 790), 18, fill=(245, 245, 248, 255))
        d.rectangle((18, 60, 451, 150), fill=(200, 40, 50, 255))
        d.text((235, 105), spec[1], font=font(FONT_B, 34), fill=(255, 255, 255), anchor="mm")
        y = 175
        for ln in spec[2]:
            col = (200, 30, 40) if ln.startswith("!") else (30, 30, 34)
            ln = ln.lstrip("!")
            d.rounded_rectangle((34, y, 436, y + 74), 14, fill=(232, 232, 238, 255))
            d.text((52, y + 37), ln, font=font(FONT_B, 32), fill=col, anchor="lm"); y += 88
    elif typ == "monitor":                                          # 防犯カメラのモニター（止め絵を白黒＋時刻）
        src, _ = still(spec[2]); g = src.convert("L").resize((640, 360)).convert("RGB")
        im = Image.new("RGBA", (700, 470), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
        d.rounded_rectangle((0, 0, 699, 469), 18, fill=(28, 30, 34, 255))
        im.paste(g, (30, 70)); d = ImageDraw.Draw(im)
        d.text((40, 35), spec[1], font=font(FONT_B, 34), fill=(255, 255, 255), anchor="lm")
        d.ellipse((620, 22, 652, 54), fill=(230, 30, 40, 255)); d.text((612, 38), "REC", font=font(FONT_B, 26), fill=(230, 30, 40), anchor="rm")
        d.text((60, 400), "02:14:37", font=font(FONT_B, 30), fill=(255, 255, 255), anchor="lm")
    else: raise ValueError(kind)
    _INSET[kind] = im
    return im

# ================================================================ 1コマを組み立てる準備（コマごとの吹き出し・UI）
def build_plan(tl):
    plan = []; ui_all = []; hud_on = False; round_label = ""
    for p, seg in zip(PANELS, tl):
        lines = seg["lines"]
        def at(a, off): return (seg["t0"] + p["pre"] * TEMPO["k_pre"] if a < 0 else lines[a]["t0"]) + off
        evs = []
        for u in p["ui"]:
            kind = u[0]; t = at(u[1], u[2]); e = dict(kind=kind, t=t)
            if kind == "move": e.update(side=u[3], small=u[4], name=u[5])
            elif kind == "hit": e.update(target=u[3], dmg=u[4], label=u[5])
            elif kind == "round": e.update(text=u[3])
            elif kind == "ko": e.update(text=u[3])
            elif kind == "note": e.update(text=u[3])
            elif kind == "big": e.update(text=u[3])
            elif kind == "hud": e.update(on=u[3])
            elif kind == "insert": e.update(name=u[3])
            elif kind == "react": e.update(who=u[3], mark=u[4], dur=u[5])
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
        if e["kind"] == "round": on = True; lab = {"ROUND 1": "R1", "ROUND 2": "R2", "ROUND 3": "R3", "ROUND 4": "R4", "FINAL ROUND": "FINAL"}[e["text"]]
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

import manga as G
LAYOUT = G.pages(PANELS, full_shots=META.get("full_shots"))
def page_top(ui_all, t): return 150 if (hud_at(ui_all, t + 0.01)[0] or hud_at(ui_all, t + 2.5)[0]) else 22   # コマの途中で HUD が出る時も上をあける

_ICON = {}
def react_icon(who, mark):
    """R11：周りの人の小さな丸い顔アイコン＋記号（META["icons"][who] の止め絵から、頭のまわりを丸く切りぬく）"""
    k = (who, mark)
    if k in _ICON: return _ICON[k]
    im, meta = still(META["icons"][who]); c = meta["chars"][who]
    cx, cy, r = c["x"] * W, c["y"] * H + 10, 170
    face = im.crop((int(cx - r), int(cy - r), int(cx + r), int(cy + r))).resize((150, 150), Image.LANCZOS).convert("RGBA")
    mask = Image.new("L", (150, 150), 0); ImageDraw.Draw(mask).ellipse((0, 0, 149, 149), fill=255)
    out = Image.new("RGBA", (240, 180), (0, 0, 0, 0)); d = ImageDraw.Draw(out)
    d.ellipse((4, 14, 166, 176), fill=(255, 255, 255, 255)); out.paste(face, (10, 20), mask)
    d.ellipse((4, 14, 166, 176), outline=(30, 30, 30, 255), width=5)
    outlined(d, (200, 50), mark, font(FONT_D, 64), (60, 120, 230), (255, 255, 255), 6)
    _ICON[k] = out
    return out

class Panel:
    """台本の1コマ＝漫画の1コマ。rect は画面の中のコマの位置（ページのコマ割り）"""
    def __init__(self, item, ui_all, rect):
        self.p = item["p"]; self.seg = item["seg"]; self.evs = item["evs"]; self.ui_all = ui_all
        self.rect = rect; x0, y0, x1, y1 = rect; self.sw, self.sh = x1 - x0, y1 - y0
        self.full = (self.sw, self.sh) == (W, H)
        sh = self.p["shot"]
        if self.p["card"] is not None: self.base = card(self.p["card"]["kind"]); self.meta = {"chars": {}}
        elif isinstance(sh, tuple): self.base = vs_card(*sh); self.meta = {"chars": {}}
        else: self.base, self.meta = still(sh)
        ls = self.seg["lines"]
        chs = self.meta["chars"]
        sp = next((l["who"] for l in ls if l["who"] in chs and 0 < chs[l["who"]]["x"] < 1 and 0 < chs[l["who"]]["y"] < 1), None)
        if sp is None: sp = next((k for k, c in chs.items() if 0 < c["x"] < 1 and 0 < c["y"] < 1 and c["z"] > 0), None)
        self.focus = (chs[sp]["x"] * W, chs[sp]["y"] * H) if sp else (W / 2, H * 0.45)
        # コマに入れる切り抜き（顔をコマの 58% の高さに）
        a = self.sw / self.sh
        if self.full: self.ch0 = H; self.cw0 = W
        else:
            ch = H / 1.04; cw = ch * a
            if cw > W: cw = W; ch = W / a
            self.ch0, self.cw0 = ch, cw
        self.seed = self.seg["i"]
        self.fs = 40 if (self.full or self.sw > 1000) else 36
        self._build_bubbles()
        self.final = None
    def crop(self, t):
        """(中心x, 中心y, 幅, 高さ)：元の止め絵のどこを、このコマに映すか"""
        p = self.p; t0 = self.seg["t0"]; dur = self.seg["t1"] - t0
        u = min(1.0, max(0.0, (t - t0) / max(dur, 1e-3))); tsec = t - t0
        if self.full:
            z, cx, cy = cam_rect(p["cam"], u, tsec, self.focus)
            return cx, cy, W / z, H / z
        z, _, _ = cam_rect(p["cam"], u, tsec, (W / 2, H / 2))
        cw, ch = self.cw0 / z, self.ch0 / z
        fx, fy = self.focus
        cx = fx; cy = fy - 0.02 * ch                                   # 頭の上が切れないよう、顔はコマの真ん中より少し下
        mode = p["cam"]; e = u * u * (3 - 2 * u)
        if mode == "pan_r": cx += (-0.08 + 0.16 * e) * cw
        if mode == "pan_l": cx += (0.08 - 0.16 * e) * cw
        if mode == "up": cy += (0.06 - 0.12 * e) * ch
        if mode == "down": cy += (-0.06 + 0.12 * e) * ch
        if mode in ("shake", "shake_in"):
            amp = 14 * max(0.0, 1 - tsec / 0.45); cx += amp * math.sin(tsec * 91); cy += amp * math.cos(tsec * 77)
        cx = min(max(cx, cw / 2), W - cw / 2); cy = min(max(cy, ch / 2), H - ch / 2)
        return cx, cy, cw, ch
    def to_slot(self, px, py, cr):
        cx, cy, cw, ch = cr
        return (px - (cx - cw / 2)) * self.sw / cw + self.rect[0], (py - (cy - ch / 2)) * self.sh / ch + self.rect[1]
    def head(self, who, cr):
        c = self.meta["chars"].get(who)
        if not c or c["z"] <= 0: return None
        x, y = self.to_slot(c["x"] * W, c["y"] * H, cr)
        x0, y0, x1, y1 = self.rect
        if x0 - 20 < x < x1 + 20 and y0 - 20 < y < y1 + 20: return (x, y)
        return None
    def _build_bubbles(self):
        ls = self.seg["lines"]; self.bubbles = []; self.marks = []
        x0, y0, x1, y1 = self.rect
        top_lim = 150 if (hud_at(self.ui_all, self.seg["t0"] + 0.01)[0] or hud_at(self.ui_all, self.seg["t0"] + 2.5)[0]) else 8
        cr = self.crop(self.seg["t0"])
        card_kind = self.p["card"]["kind"] if self.p["card"] is not None else None
        placed = []                                                       # 見えている吹き出しの箱
        right = x1 - 14
        fB = font(FONT_B, self.fs); fD = font(FONT_D, self.fs + 2)
        for k, l in enumerate(ls):
            if not l["voiced"] and not l["sub"].strip("…"): continue
            t_on = l["t0"] - 0.05; t_off = self.seg["t1"]
            sub = l["sub"]
            if card_kind == "title": continue                             # オープニングの声：文字はカードに書いてあるので、吹き出しは出さない
            if card_kind in ("hook", "manual0", "end"):                  # カードの上の台詞
                img = G.vnarr(sub, font(FONT_B, 42)) if l["who"] == "nare" else G.vbubble(sub, font(FONT_B, 42))[0]
                if card_kind == "hook": pos = (W - img.width - 120, 160)
                elif card_kind == "end": pos = (1180 - img.width // 2 + 140 * (len(ls) - 1 - k), 140)
                else: pos = (W - img.width - 30, 80) if k == 0 else (40, 80)
                self.bubbles.append((t_on, ls[k + 1]["t0"] if (k + 1 < len(ls) and card_kind == "manual0") else t_off, img, pos)); continue
            if l["who"] == "nare":
                img = G.vnarr(sub, fB)
                pos = (int(right - img.width), int(max(top_lim, y0 + 10)))
                right = pos[0] - 14
                placed.append((pos[0], pos[1], pos[0] + img.width, pos[1] + img.height))
                self.bubbles.append((t_on, t_off, img, pos)); continue
            hd = self.head(l["who"], cr)
            shout = l["style"] == "shout"; small = l["style"] == "small"
            f = fD if (shout and l["who"] == ENEMY) else fB
            col = {ENEMY: (70, 20, 60), "tomei": (40, 70, 120), "shin": (20, 40, 90)}.get(l["who"], (20, 20, 24))
            fill = (232, 244, 255) if l["who"] == "tomei" else (255, 255, 255)
            tmp, (bw, bh) = G.vbubble(sub, f, shout, small, fill=fill, col=col, dotted=l["who"] == "tomei")
            # 置き場所：コマの上の端を右から左へ。顔にかからない所を選ぶ
            cands = []
            xx = right
            while xx - bw > x0 - 40:
                cands.append((xx - bw, max(top_lim, y0 - 24))); xx -= 60
            if not cands: cands = [(x1 - bw - 10, max(top_lim, y0 - 24))]
            def bad(c):
                bx, by = c; box = (bx, by, bx + bw, by + bh); sc = 0
                if hd and box[0] - 40 < hd[0] < box[2] + 40 and box[1] < hd[1] + 60 and box[3] > hd[1] - 150: sc += 10
                for q in placed:
                    if box[0] < q[2] and box[2] > q[0] and box[1] < q[3] and box[3] > q[1]: sc += 5
                if box[0] < x0 - 30 or box[2] > x1 + 30: sc += 3
                return sc
            best = min(cands, key=lambda c: (bad(c), cands.index(c)))
            if bad(best) >= 5 and placed:                                # 入りきらない：前の吹き出しを消して、右からやり直す
                for b_ in self.bubbles:
                    if b_[1] > t_on and b_[0] < t_on: self.bubbles[self.bubbles.index(b_)] = (b_[0], t_on, b_[2], b_[3])
                placed = []; right = x1 - 14
                cands = [(right - bw - i * 60, max(top_lim, y0 - 24)) for i in range(max(1, int((right - bw - x0 + 40) / 60)))]
                best = min(cands, key=lambda c: (bad(c), cands.index(c)))
            bx, by = best
            if hd:
                img, _ = G.vbubble(sub, f, shout, small, fill=fill, col=col, tail=(hd[0] - (bx + bw / 2), hd[1] - (by + bh / 2)), dotted=l["who"] == "tomei")
            else: img = tmp
            pad = (img.width - bw) / 2
            pos = (int(bx - pad), int(by - (img.height - bh) / 2))
            placed.append((bx, by, bx + bw, by + bh)); right = bx - 10
            self.bubbles.append((t_on, t_off, img, pos))
            if hd and shout:                                             # 感情の記号
                mk = G.anger_mark(96) if l["who"] == ENEMY else (G.sweat(80) if l["who"] == "shin" else G.exclaim(font(FONT_D, 80)))
                self.marks.append((l["t0"], l["t1"] + 0.3, mk, (int(hd[0] + 80), int(hd[1] - 150))))
            elif hd and ("？" in sub or "!?" in sub or "！？" in sub):
                self.marks.append((l["t0"], l["t1"] + 0.3, G.exclaim(font(FONT_D, 70)), (int(hd[0] + 90), int(hd[1] - 170))))
        # 擬音
        self.onoma = []
        rng = random.Random(self.seed * 7 + 1)
        for name, a, off, gain in self.p["sfx"]:
            word = G.ONOMA.get(name)
            if not word: continue
            t = (self.seg["t0"] + self.p["pre"] * TEMPO["k_pre"] if a < 0 else ls[a]["t0"]) + off
            img = G.onoma_img(word, font(FONT_D, 74 if self.full else 60), (255, 235, 120) if name in ("coins", "kira", "pi", "ding", "pinpon") else (255, 255, 255),
                              rot=rng.choice((-12, -8, 8, 12)))
            x = x0 + rng.uniform(0.04, 0.22) * self.sw; y = y1 - img.height - rng.uniform(20, 80)
            self.onoma.append((t, img, (int(x), int(y))))
    def render_slot(self, t, page, final=False):
        p = self.p; t0 = self.seg["t0"]; dur = self.seg["t1"] - t0; tsec = t - t0
        cr = self.crop(t); cx, cy, cw, ch = cr
        for e in self.evs:                                              # 当たったときの小さな揺れ
            if e["kind"] in ("hit", "ko") and 0 <= t - e["t"] < 0.3:
                a = (12 if e["kind"] == "hit" else 26) * (1 - (t - e["t"]) / 0.3) * cw / self.sw; cx += a * math.sin(t * 97); cy += a * math.cos(t * 83)
        sx = cw / self.sw
        fr = self.base.transform((self.sw, self.sh), Image.AFFINE, (sx, 0, cx - cw / 2, 0, sx, cy - ch / 2), resample=Image.BILINEAR).convert("RGBA")
        L = fx_layers(); boil = int(t * 12) % 3
        def lay(im):
            if im.size != (self.sw, self.sh): im = im.resize((self.sw, self.sh), Image.BILINEAR) if self.full else \
                im.crop(((W - self.sw) // 2, (H - self.sh) // 2, (W - self.sw) // 2 + self.sw, (H - self.sh) // 2 + self.sh))
            fr.alpha_composite(im)
        if "flicker" in p["fx"] and random.Random(int(t * 12)).random() < 0.35:
            fr = Image.blend(fr, Image.new("RGBA", fr.size, (0, 0, 0, 255)), 0.45)
        if "memory" in p["fx"]:                                          # R15：回想（セピア＋白いふち＋やわらかい光の玉）
            g = ImageOps.colorize(fr.convert("L"), (60, 40, 30), (255, 238, 205)).convert("RGBA")
            fr = Image.blend(fr, g, 0.8)
            vg = Image.new("L", fr.size, 0); dv = ImageDraw.Draw(vg); m = int(min(fr.size) * 0.12)
            dv.rectangle((m, m, fr.size[0] - m, fr.size[1] - m), fill=255); vg = ImageOps.invert(vg.filter(ImageFilter.GaussianBlur(m)))
            fr = Image.composite(Image.new("RGBA", fr.size, (255, 250, 240, 255)), fr, vg.point(lambda v: int(v * 0.85)))
            rng = random.Random(self.seed + 7); bok = Image.new("RGBA", fr.size, (0, 0, 0, 0)); db = ImageDraw.Draw(bok)
            for k in range(9):
                bx, by, br = rng.uniform(0, fr.size[0]), rng.uniform(0, fr.size[1]), rng.uniform(20, 70)
                db.ellipse((bx - br, by - br, bx + br, by + br), fill=(255, 245, 220, 60))
            fr.alpha_composite(bok.filter(ImageFilter.GaussianBlur(6)))
        if "gloom" in p["fx"]: lay(L["gloom"])
        if "soft" in p["fx"]: lay(L["soft"])
        if "shuchu" in p["fx"] and tsec < max(1.6, dur * 0.6): lay(L["shuchu"][boil])
        if "speed" in p["fx"] and tsec < 1.2: lay(L["speed"][boil])
        if "sparkle" in p["fx"]:
            rng = random.Random(self.seed)
            for k in range(10):
                x, y, ph = rng.uniform(40, self.sw - 40), rng.uniform(40, self.sh - 40), rng.uniform(0, 6.28)
                s_ = 0.4 + 0.6 * max(0.0, math.sin(t * 5 + ph))
                if s_ > 0.45: paste_scaled(fr, L["star"], x, y, s_)
        x0, y0, x1, y1 = self.rect
        if not self.full:                                               # コマの枠
            d = ImageDraw.Draw(fr); d.rectangle((0, 0, self.sw - 1, self.sh - 1), outline=(250, 250, 250, 255), width=5)
        page.alpha_composite(fr, (x0, y0))
        for tt, img, pos in self.onoma:
            dt = t - tt
            if 0 <= dt < 1.3: paste_scaled(page, img, pos[0] + img.width / 2, pos[1] + img.height / 2, pop_scale(dt, 1.3), min(1.0, (1.3 - dt) / 0.25))
        for a, b, img, pos in self.marks:
            if a <= t < b: paste_scaled(page, img, pos[0], pos[1], 1.0 + 0.08 * math.sin(t * 14))
        ri = 0
        for e in self.evs:                                              # R11：コマの隅のちびキャラの反応
            if e["kind"] == "react" and e["t"] <= t < e["t"] + e["dur"] and not final:
                im = react_icon(e["who"], e["mark"]); dt = t - e["t"]
                paste_scaled(page, im, x0 + 20 + im.width / 2, y0 + 30 + im.height / 2 + ri * 170, pop_scale(dt, 1.25)); ri += 1
        for e in self.evs:                                              # 差しこみのコマ（マニュアル・レジ）
            if e["kind"] == "insert" and t >= e["t"] and not final:          # 前のコマ（残す絵）には差しこみを描かない
                im = inset(e["name"]); v = min(1.0, (t - e["t"]) / 0.18)
                paste_scaled(page, im, min(W - im.width / 2 - 40, x0 + im.width / 2 + 30) + (1 - v) * 300, min(H - im.height / 2 - 20, H * 0.7), 1.0)
        for a, b, img, pos in self.bubbles:
            if a <= t < b:
                paste_scaled(page, img, pos[0] + img.width / 2, pos[1] + img.height / 2, pop_scale(t - a, 1.1))
        if p["card"] is not None and p["card"]["kind"] == "small":
            d = ImageDraw.Draw(page); outlined(d, (W / 2, H / 2), p["card"]["text"], font(FONT_B, 72), (230, 230, 240), (0, 0, 0), 2)

class Renderer:
    def __init__(self, tl):
        self.plan, self.ui_all = build_plan(tl)
        self.starts = [it["seg"]["t0"] for it in self.plan]
        self.cache = {}; self.finals = {}
    def panel(self, i):
        if i not in self.cache:
            pid, idx, n = LAYOUT[i]
            first = i - idx
            top = page_top(self.ui_all, self.plan[first]["seg"]["t0"])
            rect = G.slot_rects(n, top, 1058)[idx] if n else (0, 0, W, H)
            self.cache = {k: v for k, v in self.cache.items() if k >= first}
            self.cache[i] = Panel(self.plan[i], self.ui_all, rect)
        return self.cache[i]
    def frame(self, t):
        i = max(0, int(np.searchsorted(self.starts, t, side="right")) - 1)
        pid, idx, n = LAYOUT[i]
        page = Image.new("RGBA", (W, H), (12, 12, 16, 255))
        for j in range(i - idx, i):                                     # 同じページの前のコマ（最後の状態のまま残す）
            if j not in self.finals:
                pg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); pj = self.panel(j)
                pj.render_slot(self.plan[j]["seg"]["t1"] - 0.02, pg, final=True)
                self.finals = {k: v for k, v in self.finals.items() if k >= i - idx}; self.finals[j] = pg
            page.alpha_composite(self.finals[j])
        cur = self.panel(i)
        if n and t - cur.seg["t0"] < 0.14:                              # 新しいコマがすべりこむ
            pg = Image.new("RGBA", (W, H), (0, 0, 0, 0)); cur.render_slot(t, pg)
            v = (t - cur.seg["t0"]) / 0.14
            page.alpha_composite(pg.transform((W, H), Image.AFFINE, (1, 0, -(1 - v) * 80, 0, 1, 0)))
        else: cur.render_slot(t, page)
        self.overlay(page, cur, t)
        return page.convert("RGB")
    def overlay(self, fr, cur, t):
        on, lab = hud_at(self.ui_all, t)
        if on: draw_hud(fr, self.ui_all, t, lab)
        for e in cur.evs:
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
                paste_scaled(fr, im, x, 960, 1.0, min(1.0, (2.4 - dt) / 0.2))
            elif k == "hit" and dt < 0.9:
                if dt < 0.12: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(120 * (1 - dt / 0.12)))))
                tx = 460 if e["target"] == ENEMY else 1460
                paste_scaled(fr, text_img("-%d" % e["dmg"], font(FONT_D, 64), (255, 80, 80), (0, 0, 0), 6), tx, 190 - dt * 60, 1.0, min(1.0, (0.9 - dt) / 0.3))
                if e["label"]: paste_scaled(fr, text_img(e["label"], font(FONT_D, 96), (255, 230, 60), (120, 20, 0), 8, -6), W * 0.5, H * 0.55, pop_scale(dt, 1.5), min(1.0, (0.9 - dt) / 0.25))
            elif k == "miss" and dt < 1.1:
                paste_scaled(fr, text_img("MISS", font(FONT_D, 150), (200, 200, 210), (30, 30, 40), 10, 5), W * 0.5, H * 0.66, pop_scale(dt), min(1.0, (1.1 - dt) / 0.25))
            elif k == "ko" and dt < 1.6:
                if dt < 0.15: fr.alpha_composite(Image.new("RGBA", (W, H), (255, 255, 255, int(200 * (1 - dt / 0.15)))))
                paste_scaled(fr, text_img(e["text"], font(FONT_D, 300), (235, 40, 40), (255, 255, 255), 16, 8), W / 2, H * 0.64, pop_scale(dt, 1.8), min(1.0, (1.6 - dt) / 0.25))
            elif k == "big" and dt < 1.5:                               # R14：決めの瞬間の、コマいっぱいの大きな赤い擬音（ななめ）
                im = G.vtext(e["text"], font(FONT_D, 250), (230, 30, 40), (255, 255, 255), 16, pitch=0.9).rotate(-12, expand=True, resample=Image.BICUBIC)
                paste_scaled(fr, im, W * 0.2, H * 0.5, pop_scale(dt, 1.7), min(1.0, (1.5 - dt) / 0.3))
            elif k == "note" and dt < 2.6:
                im = text_img(e["text"], font(FONT_B, 46), (20, 20, 20), (255, 225, 60), 0)
                bg = Image.new("RGBA", (im.width + 20, im.height), (255, 225, 60, 240)); bg.alpha_composite(im, (10, 0))
                paste_scaled(fr, bg, W / 2, H - 70, pop_scale(dt, 1.15), min(1.0, (2.6 - dt) / 0.2))
            elif k == "next":
                d = ImageDraw.Draw(fr, "RGBA")
                if dt > 0.2:
                    im = G.vtext("次の夜――", font(FONT_B, 70), (255, 225, 140), (0, 0, 0), 6); fr.alpha_composite(im, (W - im.width - 60, 40))
                if dt > 0.7:
                    im = G.vtext(META["next"], font(FONT_D, 84), (255, 255, 255), (40, 0, 30), 8); fr.alpha_composite(im, (W - im.width - 190, 40))
                if dt > 1.6:
                    im = G.vtext("次の客は、だれ？\nコメントで予想してください", font(FONT_B, 54), (120, 230, 255), (0, 0, 0), 6); fr.alpha_composite(im, (60, 40))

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
            pan = META.get("pan", {}).get(l["who"], 0.0)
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
           "chime": lambda: R.chime([B.nf("C5"), B.nf("E5"), B.nf("G5"), B.nf("C6")], 0.09, 1.2) * 0.8, "ko_bell": lambda: K11.ko_bell() * 0.5,
           "bonk": lambda: mx(R.lp(R.kick(160, 90, 0.25, 0.05), 1500), R.bp(R.noise(0.12), 1500, 5000) * R.dec(0.12, 0.02) * 0.6, tone(1800, 0.4, 0.12) * 0.2),
           "shutter": lambda: mx(R.hp(R.noise(0.04), 2500) * R.dec(0.04, 0.008), np.concatenate([np.zeros(int(SR * 0.05)), R.hp(R.noise(0.04), 2500) * R.dec(0.04, 0.008)])) * 0.7,
           "notify": lambda: mx(tone(1760, 0.12, 0.05) * 0.5, np.concatenate([np.zeros(int(SR * 0.08)), tone(2349, 0.18, 0.07) * 0.5])),
           "splat": lambda: mx(R.lp(R.noise(0.2), 900) * R.dec(0.2, 0.05), sweep(400, 120, 0.15) * np.exp(-R.tt(0.15) / 0.06) * 0.6),
           "click": lambda: mx(R.hp(R.noise(0.03), 3000) * R.dec(0.03, 0.006), tone(3200, 0.05, 0.01) * 0.3),
           "poof": lambda: mx(R.bp(R.noise(0.5), 300, 2500) * np.sin(np.pi * R.tt(0.5) / 0.5) * 0.8, R.lp(R.kick(120, 60, 0.3, 0.08), 800) * 0.6),
           "rain": lambda: R.lp(R.hp(R.noise(4.0), 600), 7000) * np.minimum(1, np.minimum(R.tt(4.0) / 0.6, (4.0 - R.tt(4.0)) / 1.2)) * 0.45,
           "geta": lambda: mx(R.bp(R.noise(0.12), 900, 3000) * R.dec(0.12, 0.025), tone(620, 0.12, 0.04) * 0.5, tone(930, 0.1, 0.03) * 0.3),
           "splash": lambda: mx(R.bp(R.noise(0.6), 500, 6000) * R.dec(0.6, 0.18) * 0.9, R.lp(R.kick(140, 60, 0.2, 0.05), 900) * 0.4),
           "echo": lambda: mx(*[np.concatenate([np.zeros(int(SR * 0.28 * k)), R.bp(R.noise(0.35), 600, 3000) * np.sin(np.pi * R.tt(0.35) / 0.35) * (0.5 * 0.55 ** k)]) for k in range(4)]),
           "shoki": lambda: R.bp(R.noise(0.9), 1200, 7000) * (0.4 + 0.6 * np.abs(np.sin(2 * np.pi * 3.3 * R.tt(0.9)))) * np.sin(np.pi * R.tt(0.9) / 0.9) * 0.6,
           "suzu": lambda: mx(tone(2637, 0.9, 0.25) * 0.35, tone(3951, 0.7, 0.18) * 0.25, tone(5274, 0.5, 0.1) * 0.15),
           "scratch": lambda: R.bp(R.noise(0.8), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 9 * R.tt(0.8)))) * np.exp(-R.tt(0.8) / 0.5) * 0.7,
           "blow": lambda: R.lp(R.noise(0.6), 1800) * np.sin(np.pi * R.tt(0.6) / 0.6) * 0.35,
           "pour": lambda: mx(R.bp(R.noise(1.4), 300, 5000) * np.minimum(1, R.tt(1.4) / 0.05) * np.exp(-R.tt(1.4) / 0.6) * 0.9, R.lp(R.kick(120, 50, 0.3, 0.08), 700) * 0.5),
           "pen": lambda: R.bp(R.noise(1.0), 2500, 8000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 7 * R.tt(1.0)))) * 0.35,
           "tape": lambda: R.bp(R.noise(0.45), 1500, 7000) * np.sin(np.pi * R.tt(0.45) / 0.45) * 0.5,
           "buzz": lambda: (np.sign(np.sin(2 * np.pi * 120 * R.tt(0.8))) * 0.12 * (np.random.rand(int(SR * 0.8)) > 0.4))}
    for item in plan:
        p, seg = item["p"], item["seg"]; ls = seg["lines"]
        for name, a, off, gain in p["sfx"]:
            t = (seg["t0"] + p["pre"] * TEMPO["k_pre"] if a < 0 else ls[a]["t0"]) + off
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
    wav = os.path.join(HERE, "ep%s_audio.wav" % EPN)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    print("wrote", wav, "%.1fs" % (len(out) / SR))
    return wav

# ================================================================ 映像の書き出し（4つに分けて並列）
def render_range(args):
    f0, f1, path = args
    tl = json.load(open(os.path.join(HERE, "ep%s_timeline.json" % EPN)))
    R_ = Renderer(tl)
    ff = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-",
                           "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", path], stdin=subprocess.PIPE)
    for f in range(f0, f1):
        ff.stdin.write(R_.frame(f / FPS).tobytes())
    ff.stdin.close(); ff.wait()
    return path

def main():
    tl = timeline(); write_timeline(tl)
    if "--timeline" in sys.argv: return
    plan, ui_all = build_plan(tl)
    if "--frames" in sys.argv:
        os.makedirs(os.path.join(HERE, "check_ep%s" % EPN), exist_ok=True)
        R_ = Renderer(tl)
        for ts in sys.argv[sys.argv.index("--frames") + 1].split(","):
            t = float(ts); R_.frame(t).save(os.path.join(HERE, "check_ep%s" % EPN, "t%07.2f.jpg" % t), quality=90)
        return
    if "--audio" in sys.argv: build_audio(tl, plan, ui_all); return
    wav = build_audio(tl, plan, ui_all)
    N = int(math.ceil(tl[-1]["t1"] * FPS))
    from multiprocessing import Pool
    k = int(os.environ.get("JOBS", "4")); step = (N + k - 1) // k
    parts = [(a, min(N, a + step), os.path.join(HERE, "part_ep%s_%d.mp4" % (EPN, j))) for j, a in enumerate(range(0, N, step))]
    with Pool(k) as pool: pool.map(render_range, parts)
    lst = os.path.join(HERE, "parts_ep%s.txt" % EPN)
    open(lst, "w").write("".join("file '%s'\n" % os.path.basename(p[2]) for p in parts))
    vid = os.path.join(HERE, "video_ep%s.mp4" % EPN)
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
