"""
yt/manga.py ― 漫画動画の部品（縦書きの文字・縦長の吹き出し・語りの四角・擬音・感情の記号・コマ割り）
  実物の漫画動画（2026-12-10 にサムネと本編のコマで確認）に合わせた形：
  ・画面＝漫画のコマ。1コマを中央に置き左右は黒／2〜3コマを横に並べる。広い絵とカードは画面いっぱい
  ・台詞はすべて縦書き。吹き出しは縦長の白い楕円で、コマの上の端に置き、同じコマの台詞は残していく
  ・語りは白い四角＋黒い枠の縦書きで、コマの右上
  ・擬音（バンッ・チャリン…）と、汗・怒りマーク・「!?」をコマの中に描く
  絵柄・キャラ・話はまねしない（まねるのはコマの割り方と文字の置き方だけ）。
"""
import math, re
from PIL import Image, ImageDraw, ImageFont, ImageFilter

_FC = {}
def font(path, size):
    k = (path, size)
    if k not in _FC: _FC[k] = ImageFont.truetype(path, size)
    return _FC[k]

ROT = set("ー―～〜…‥（）「」『』【】〈〉《》＜＞-~()[]=＝→←")          # 縦書きで90度まわす字
SMALL = set("ぁぃぅぇぉっゃゅょゎァィゥェォッャュョヮヵヶ")
PUNCT = set("、。，．")

def tokens(line):
    """縦書きの1字ずつ（2〜3桁の数字・!? は横に並べて1マス＝縦中横）"""
    out = []; i = 0
    s = line.replace("!?", "⁉").replace("！？", "⁉").replace("?!", "⁈").replace("？！", "⁈")
    while i < len(s):
        m = re.match(r"[0-9０-９]{2,3}|[A-Za-z]\.?(?=[A-Za-z]\.)", s[i:])
        if m and m.group(0)[0].isdigit():
            out.append(("tcy", m.group(0))); i += len(m.group(0)); continue
        c = s[i]
        if c == "⁉": out.append(("tcy", "!?"))
        elif c == "⁈": out.append(("tcy", "?!"))
        elif c in "！!": out.append(("ch", "！"))
        elif c in "？?": out.append(("ch", "？"))
        elif c == " ": out.append(("sp", " "))
        else: out.append(("ch", c))
        i += 1
    return out

def vtext(text, f, fill=(20, 20, 24), stroke=None, sw=0, lead=1.18, pitch=1.02):
    """縦書きの文字の画像（RGBA）。text の改行＝列（右から左）"""
    cols = text.split("\n"); fs = f.size
    cw = int(fs * lead); n = max(len(tokens(c)) for c in cols)
    W = cw * len(cols) + sw * 2 + 8; H = int(fs * pitch * n + fs * 0.3) + sw * 2 + 8
    im = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    for ci, col in enumerate(cols):
        x = W - sw - 4 - cw * ci - cw / 2
        y = sw + 4
        for kind, c in tokens(col):
            cell = Image.new("RGBA", (fs + sw * 2 + 8, fs + sw * 2 + 8), (0, 0, 0, 0)); d = ImageDraw.Draw(cell)
            cx, cy = cell.width / 2, cell.height / 2
            if kind == "tcy":
                ff = font(f.path, int(fs * (0.8 if len(c) == 2 else 0.6)))
                d.text((cx, cy), c, font=ff, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)
            elif kind == "sp": pass
            else:
                d.text((cx, cy), c, font=f, fill=fill, anchor="mm", stroke_width=sw, stroke_fill=stroke)
                if c in ROT: cell = cell.rotate(-90, resample=Image.BICUBIC)
            ox, oy = 0, 0
            if kind == "ch" and c in PUNCT: ox, oy = fs * 0.55, -fs * 0.55
            if kind == "ch" and c in SMALL: ox, oy = fs * 0.1, -fs * 0.1
            im.alpha_composite(cell, (int(x - cell.width / 2 + ox), int(y + oy - sw - 4)))
            y += fs * pitch
    return im

def vbubble(text, f, shout=False, small=False, fill=(255, 255, 255), line=(20, 18, 24), col=(20, 20, 24), tail=None, dotted=False):
    """縦長の吹き出し。tail=(dx,dy)：吹き出しの中心から話し手へ"""
    tx = vtext(text, f, col)
    bw, bh = int(tx.width * 1.45 + 46), int(tx.height * 1.22 + 60)
    pad = 80
    im = Image.new("RGBA", (bw + pad * 2, bh + pad * 2), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    cx, cy = im.width / 2, im.height / 2
    lw = 6
    if tail is not None:
        dx, dy = tail; n = math.hypot(dx, dy) or 1; dx, dy = dx / n, dy / n
        tip = (cx + dx * (bw / 2 + 62), cy + dy * (bh / 2 + 62)); px, py = -dy, dx
        base = (cx + dx * bw * 0.32, cy + dy * bh * 0.32)
        pts = [(base[0] + px * 26, base[1] + py * 26), tip, (base[0] - px * 26, base[1] - py * 26)]
        d.polygon(pts, fill=fill); d.line([pts[0], tip, pts[2]], fill=line, width=lw)
    if shout:
        pts = []; n = 30
        for i in range(n * 2):
            a = math.pi * i / n; r = 1.0 if i % 2 == 0 else 0.84
            pts.append((cx + math.cos(a) * bw / 2 * r * 1.06, cy + math.sin(a) * bh / 2 * r * 1.04))
        d.polygon(pts, fill=fill); d.line(pts + [pts[0]], fill=line, width=lw, joint="curve")
    else:
        d.ellipse((cx - bw / 2, cy - bh / 2, cx + bw / 2, cy + bh / 2), fill=fill, outline=line, width=lw)
        if dotted or small:
            for a in range(0, 360, 10):
                r = math.radians(a); x0, y0 = cx + math.cos(r) * (bw / 2 - 12), cy + math.sin(r) * (bh / 2 - 12)
                d.ellipse((x0 - 3, y0 - 3, x0 + 3, y0 + 3), fill=(150, 180, 215, 255))
    if tail is not None:                                        # 付け根の線を消す
        base2 = (cx + dx * bw * 0.46, cy + dy * bh * 0.46)
        d.polygon([(base2[0] + px * 20, base2[1] + py * 20), (base2[0] + dx * 20, base2[1] + dy * 20), (base2[0] - px * 20, base2[1] - py * 20),
                   (base2[0] - dx * 26, base2[1] - dy * 26)], fill=fill)
    im.alpha_composite(tx, (int(cx - tx.width / 2), int(cy - tx.height / 2)))
    return im, (bw, bh)

def vnarr(text, f):
    """語り：白い四角＋黒い枠の縦書き"""
    tx = vtext(text, f, (20, 20, 24))
    w, h = tx.width + 36, tx.height + 30
    im = Image.new("RGBA", (w + 10, h + 10), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    d.rectangle((6, 6, w + 6, h + 6), fill=(0, 0, 0, 90))
    d.rectangle((0, 0, w, h), fill=(255, 255, 255, 255), outline=(15, 15, 15, 255), width=5)
    im.alpha_composite(tx, (18, 15))
    return im

# ---------------------------------------------------------------- 擬音・感情の記号
ONOMA = {"bang": "バンッ", "don": "ドンッ", "door_bang": "バァン", "swish": "シュッ", "pinpon": "ピンポーン", "coins": "チャリン",
         "kira": "キラッ", "step": "コツ…", "curse": "ゴゴゴ", "page": "パラッ", "thump": "ドンッ", "crunch": "もぐ",
         "pi": "ピッ", "wind": "ヒュオォ", "ding": "チーン", "drone": None,
         "bonk": "ゴンッ", "click": "カチッ", "poof": "ボフン", "shutter": "パシャ", "notify": "ピコン", "splat": "べちゃ", "buzz": "ジジッ",
         "rain": None, "geta": "カラン", "splash": "バシャッ", "tape": "ビーッ", "pour": "ザバーッ", "pen": "カキカキ", "suzu": "チリン", "scratch": "バリバリッ", "blow": "ふー", "shoki": "ショキショキ", "echo": None}
def onoma_img(word, f, col=(255, 255, 255), stroke=(20, 10, 20), rot=-10):
    tx = vtext(word, f, col, stroke, 10, pitch=0.92)
    return tx.rotate(rot, expand=True, resample=Image.BICUBIC)

def anger_mark(size=90, col=(225, 40, 50)):
    """怒りマーク（4つの弧が中心を向く）"""
    im = Image.new("RGBA", (size, size), (0, 0, 0, 0)); d = ImageDraw.Draw(im); c = size / 2; a = size * 0.3; r = size * 0.26
    for sx, sy, a0 in ((-1, -1, 0), (1, -1, 90), (1, 1, 180), (-1, 1, 270)):
        x, y = c + sx * a, c + sy * a
        d.arc((x - r, y - r, x + r, y + r), a0 + 8, a0 + 82, fill=col, width=int(size * 0.11))
    return im
def sweat(size=70):
    im = Image.new("RGBA", (size, int(size * 1.6)), (0, 0, 0, 0)); d = ImageDraw.Draw(im)
    for k, (x, y, r) in enumerate(((size * 0.3, size * 0.4, size * 0.2), (size * 0.72, size * 0.9, size * 0.15))):
        d.polygon([(x, y - r * 2.2), (x - r, y), (x + r, y)], fill=(150, 210, 255, 255))
        d.ellipse((x - r, y - r, x + r, y + r), fill=(150, 210, 255, 255), outline=(30, 60, 110, 255), width=3)
    return im
def exclaim(f):
    return vtext("!?", f, (240, 60, 40), (255, 255, 255), 6)

# ---------------------------------------------------------------- コマ割り
FULL_SHOTS = {"s_store_wide", "s_door_empty", "s_door_hat", "s_door_dark", "s_binbo_enter", "s_binbo_full", "s_binbo_push", "s_store_curse",
              "s_binbo_back", "s_rei_walk", "s_rei_face_binbo", "s_rei_take", "s_door_leave", "s_next_sil", "s_endcard", "s_hook_slam",
              "s_counter_wide", "s_steamer", "s_hat_floor", "s_hat_float", "s_bun_ready", "s_binbo_grab", "s_shin_bow", "s_rei_stop",
              "s_rei_hand_bun", "s_bun_half", "s_coins", "s_tomei_coins", "s_binbo_ko"}
def pages(panels, max_n=3, full_shots=None):
    """コマを「ページ」にまとめる。返り値：コマごとの (ページ番号, ページ内の位置, ページのコマ数)。0 コマ＝画面いっぱい"""
    out = [None] * len(panels); run = []; pid = [0]
    def flush():
        if not run: return
        n = len(run); sizes = []
        while n > 0:
            k = 2 if n == 4 else min(max_n, n); sizes.append(k); n -= k
        i = 0
        for k in sizes:
            for j in range(k): out[run[i + j]] = (pid[0], j, k)
            pid[0] += 1; i += k
        run.clear()
    for i, p in enumerate(panels):
        sh = p["shot"]
        full = p["card"] is not None or isinstance(sh, tuple) or sh in (full_shots if full_shots is not None else FULL_SHOTS) or p.get("layout") == "full"
        brk = p["chapter"] is not None or any(u[0] == "round" for u in p["ui"])
        if brk: flush()
        if full:
            flush(); out[i] = (pid[0], 0, 0); pid[0] += 1
        else:
            run.append(i)
            if p.get("layout") == "break": flush()
    flush()
    return out

def slot_rects(n, top, bottom, W=1920, gut=16, margin=20):
    if n == 0: return [(0, 0, W, 1080)]
    if n == 1:
        w = 1120; return [((W - w) // 2, top, (W + w) // 2, bottom)]
    w = (W - margin * 2 - gut * (n - 1)) // n
    rs = [(margin + i * (w + gut), top, margin + i * (w + gut) + w, bottom) for i in range(n)]
    return rs[::-1]                                              # 右から左へ読む（漫画の順）
