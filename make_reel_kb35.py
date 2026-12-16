"""
make_reel_kb35.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第35話「肉まんも、いかがですか」（狼男）
  1) --voice で声（kb35_voice.npy / kb35_lines.json）。台詞の途中に0.5秒以上の無音があれば知らせる
  2) create_kb35.py → post_kb6.py --src frames_KB35 --dst frames_KB35_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep35.mp4（--ui なら音と字幕だけ）
  型G 共感コメディ・L1。尺25.0秒・0秒目に一番おかしい絵（2026-12-13 ユーザー指示）。§19 C2（レイの次の一手は？ A カーテンをしめる／B 肉まんを半分に）＋F1・F2。
  冒頭で第34話の予告（狼男）を回収。絶対事項：バトル・レシート（3.5秒以上）・予告の「当てた人は、次の話で紹介します」。
  当てた人：環境変数 KB35_WINNERS（ユーザーに聞いた名前。何人もいれば「／」で区切る。いなければ「なし」）。未設定のまま本番は作らない。
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB35 as LINES0
from kb35_timing import *
import kb35_timing as TM
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
TAIL = 0.0
# 第34話の予告（狼男）を当てた人（ユーザーに聞いて入れる。作らない）
WINNERS = os.environ.get("KB35_WINNERS")
NONE_WIN = WINNERS in ("なし", "")
if WINNERS is None and "--voice" not in sys.argv and "--ui" not in sys.argv:
    sys.exit("KB35_WINNERS が未設定：第34話の予告を当てた人をユーザーに聞いて入れる（いなければ「なし」）")
# 絵を止める所（描いた絵の時刻, 秒数）：当てた人がいれば、狼男の「…カップ麺、ひとつ」とレイの「…肉まんも、いかがですか」のあいだ（レイのアップ）で 1.6秒止めて、レイの声で一言返す
HOLDS = [(1.90, 1.6)] if (WINNERS and not NONE_WIN) else []   # 1.85 だと止まる絵が切りかえ前の狼男（1.79秒のコマ）になった
def sh(t): return t + sum(h for a, h in HOLDS if t >= a)
for _k in [k for k in dir(TM) if k.isupper()]:
    globals()[_k] = sh(getattr(TM, _k))
DUR = END
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
HOLD = bool(HOLDS); HOLD_AT = HOLDS[0][0] if HOLD else 0.0
HOLD_LINES = [(HOLD_AT + 0.3, HOLD_AT + 1.45, "…よく、\\N見てますね", "よく、みてますね", "normal", "rei")] if HOLD else []
WOLF_VOICE = int(os.environ.get("WOLF_VOICE", "593129376"))        # 蒼月ハヤテ：ぶっきらぼうな青年
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "wolf": (WOLF_VOICE, WOLF_VOICE, -0.02, 1.0, 1.2),       # 狼男：ぶっきらぼう
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "wolf": (0, 0, 1.1, 0.03)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "肉まんもいかがですか"]
R.LINES = sorted([(sh(a), sh(b)) + tuple(r) for a, b, *r in LINES0] + HOLD_LINES, key=lambda l: l[0])
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("カップ麺", "かっぷめん"), ("肉まん", "にくまん"), ("半分", "はんぶん"), ("見せちゃった", "みせちゃった"), ("戻った", "もどった")]
R.VV_READ += [("深夜", "しんや")]
VOICE_NPY = os.path.join(HERE, "kb35_voice.npy"); LINES_JSON = os.path.join(HERE, "kb35_lines.json")
if HOLD:   # 止めを入れた版の声は別ファイル（描画用の kb35_lines.json を変えない）
    VOICE_NPY = os.path.join(HERE, "kb35_reel_voice.npy"); LINES_JSON = os.path.join(HERE, "kb35_reel_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: wolf,{f},70,&H0090C0E0,&H0090C0E0,&H00203050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：狼男 × レイ（絶対事項：毎話バトル）
FIGHT = FIGHT0; HUD0 = FIGHT - 0.6; HUD_END = RECEIPT - 0.05
D1 = HOWL + 1.0; D2 = CLAW + 0.6                          # 遠ぼえ・三日月ひっかきの瞬間（create_kb35 と同じ）
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_wolf(t):
    return 100 - 33 * ramp(t, HIT1, 0.3) - 33 * ramp(t, HIT2, 0.3) - 34 * ramp(t, HIT3, 0.3)
def hp_rei(t):
    return 100 - 30 * ramp(t, D1, 0.3) - 35 * ramp(t, D2, 0.3)

# ---- レシート（絶対事項）：K.O. のあと、決め台詞の前。表示 3.5秒以上・全行そろって 2.5秒以上
RECEIPT_ROWS = [("深夜2時のコンビニ", 36, "&H202020&"), ("3:52　担当 レイ", 22, "&H404040&"),
                ("カップ麺 ×1　　　　　 ¥230", 26, "&H202020&"), ("肉まん ×1　　　　　　 ¥150", 26, "&H202020&"),
                ("――――――――――――", 22, "&H606060&"),
                ("合計　¥380", 42, "&H202020&"), ("おつり　¥620", 28, "&H202020&"),
                ("満月 → 半月に 変更", 28, "&H2020C0&")]
RECEIPT_SHOW = (3.85, 2.66)
_last = RECEIPT + 0.35 + 0.12 * (len(RECEIPT_ROWS) - 1)
assert abs(RECEIPT_SHOW[0] - ((TAG - 0.15) - RECEIPT)) < 0.02 and abs(RECEIPT_SHOW[1] - ((TAG - 0.15) - _last)) < 0.02, "RECEIPT_SHOW を実際の時刻に合わせる"
assert RECEIPT_SHOW[0] >= 3.5 and RECEIPT_SHOW[1] >= 2.5

OVER = []   # (png, x, y, t0, t1)：ASS の座標（720x1280）で中心を指定
def has_emoji(s): return any(ord(c) > 0xFFFF or 0x2600 <= ord(c) <= 0x27BF for c in s)
def name_png(text, fs):
    """白文字・黒ふちの1行を、色の絵文字つきで画像にする（1080x1920 用に 1.5倍）"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    px, bd = int(fs * 1.5), 6
    fj = ImageFont.truetype("/usr/share/fonts/opentype/ipafont-gothic/ipagp.ttf", px)
    fsym = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", int(px * 0.8))
    fe = ImageFont.truetype("/usr/share/fonts/truetype/noto/NotoColorEmoji.ttf", 109)
    H_ = int(px * 1.5); parts = []
    for ch in text:
        if ord(ch) > 0xFFFF:
            im = Image.new("RGBA", (160, 160)); ImageDraw.Draw(im).text((10, 10), ch, font=fe, embedded_color=True)
            im = im.crop(im.getbbox()); h = int(px * 0.9); im = im.resize((max(1, int(im.width * h / im.height)), h), Image.LANCZOS)
            ring = Image.new("RGBA", (im.width + 8, im.height + 8)); a = Image.new("L", ring.size); a.paste(im.getchannel("A"), (4, 4))
            ring.paste((255, 255, 255, 255), (0, 0), a.filter(ImageFilter.MaxFilter(7))); ring.alpha_composite(im, (4, 4))   # 黒いハートが暗いカードに消えないよう白いふち
            parts.append(("img", ring, ring.width + 4))
        else:
            f = fsym if 0x2600 <= ord(ch) <= 0x27BF else fj
            parts.append(("txt", (ch, f), int(f.getlength(ch))))
    W_ = sum(w for _, _, w in parts) + 2 * bd + 8
    out = Image.new("RGBA", (W_, H_)); d = ImageDraw.Draw(out); x = bd + 4
    for kind, v, w in parts:
        if kind == "img": out.alpha_composite(v, (x, (H_ - v.height) // 2))
        else:
            ch, f = v; d.text((x, H_ // 2), ch, font=f, fill=(255, 255, 255, 255), stroke_width=bd, stroke_fill=(0, 0, 0, 255), anchor="lm")
        x += w
    path = os.path.join(HERE, "kb35_name.png"); out.save(path); return path

def build_ui(path):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    T = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def move(t0, t1, small, name, col):
        S(t0, t1, para(0, 300, 620, 410, 30), "&H000000&", "&H40&", 12, r"\move(-620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs%d\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(640 / max(1, len(name)))), col, name), 13)
    def emove(t0, t1, small, name, y0=840):
        S(t0, t1, para(100, y0, 720, y0 + 110, 30), "&H302010&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,%d,690,%d,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % (y0 + 25, y0 + 25, small), 13)
        E(t0, t1, "count", r"{\an6\move(1020,%d,690,%d,0,120)\fs%d\c&HFFF0E8&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (y0 + 75, y0 + 75, min(50, int(560 / max(1, len(name)))), name), 13)
    def flash(t0, col="&HFFFFFF&"):
        S(t0, t0 + 0.25, rect(0, 0, 720, 1280), col, "&H60&", 19, r"\fad(0,220)")
    def dmg(x, y, txt, t0, col="&H3030FF&"):
        T(x, y, 54, col, txt, t0, t0 + 0.8, 18, r"\move(%d,%d,%d,%d,0,800)\t(500,800,\alpha&HFF&)" % (x, y, x, y - 60), 5)
    def bar(x0, x1, y0, y1, hpf, t0, t1, col):
        t = t0; step = 1 / 24
        while t < t1 - 1e-6:
            u = min(t1, t + step); hk = max(0.0, hpf(t)); low = hk <= 40
            S(t, u, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
            if hk > 0: S(t, u, para(x0, y0, x0 + (x1 - x0) * hk / 100, y1), ("&H3030F0&" if int(t * 6) % 2 else "&H2020C0&") if low else col, "&H00&", 12)
            t = u
    # ---- 冒頭：0秒目から見出し（説明から入らない）→ 前回の答え（第34話の予告の回収）
    A0 = 1.6
    S(0.0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, A0, 11, "", 5)
    T(360, 200, 56, "&H90C0E0&", "耳が生えた客", 0.0, A0, 11, "", 6, "&H203050&")
    A1 = HUD0 - 0.05
    S(A0, A1, rect(30, 60, 690, 340), "&H000000&", "&H28&", 14, pop)
    T(360, 108, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", A0, A1, 15, pop, 3)
    T(360, 175, 64, "&H90C0E0&", "狼男", A0 + 0.2, A1, 15, pop, 6, "&H203050&")
    if NONE_WIN:   # 当てた人がいない（ユーザー確認）
        T(360, 250, 34, "&HFFFFFF&", "当てた人：なし", A0 + 0.5, A1, 15, pop, 4)
        T(360, 300, 24, "&HC0C0C0&", "次の公開までに当てた人は、動画で紹介します", A0 + 0.7, A1, 15, r"\fad(150,0)", 2)
    else:
        names = [w for w in WINNERS.split("／") if w]
        if len(names) == 1 and has_emoji(WINNERS):   # 絵文字入りの名前（ユーザー指示：絵文字も入れる）→ 画像にして重ねる（ASS は色の絵文字を描けない）
            OVER.append((name_png("当てた人：" + WINNERS, 32 if len(WINNERS) > 16 else 38), 360, 250, A0 + 0.7, A1))
            T(360, 300, 28, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
        elif len(names) == 1:
            T(360, 250, 32 if len(WINNERS) > 16 else 38, "&HFFFFFF&", "当てた人：" + WINNERS, A0 + 0.7, A1, 15, pop, 4)
            T(360, 300, 28, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
        else:   # 何人もいるとき：2行に分ける
            T(360, 238, 30, "&HFFFFFF&", "当てた人：" + names[0], A0 + 0.7, A1, 15, pop, 4)
            T(360, 280, 30 if len("・".join(names[1:])) <= 30 else 24, "&HFFFFFF&", "・".join(names[1:]), A0 + 0.7, A1, 15, pop, 4)
            T(360, 318, 24, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    NOTE(360, 1200, "※狼男＝満月を見ると、オオカミに変身する人", HENSHIN + 0.1, HENSHIN + 1.4, 28)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_wolf, HUD0, HUD_END, "&H90C0E0&")
    T(120, 86, 22, "&H90C0E0&", "狼男", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "まるいものに弱い客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 760, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 770, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(450,600,\alpha&HFF&)", 9, "&H000060&")
    emove(HOWL + 0.1, MISE - 0.1, "狼男の技", "遠ぼえ")
    flash(D1, "&HE0E0E0&"); dmg(470, 200, "-30", D1)
    emove(CLAW + 0.1, CHOICE - 0.1, "狼男の技", "三日月ひっかき")
    flash(D2, "&HE0E0E0&"); dmg(470, 200, "-35", D2)
    T(360, 660, 90, "&H3030FF&", "PINCH", D2 + 0.2, CHOICE - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    # ---- §19 C2：レイが動く直前に「レイの次の一手は？ A カーテンをしめる／B 肉まんを半分に」→ 答えは本編（B）
    S(CHOICE, HANBUN + 0.6, rect(60, 820, 660, 1110), "&H000000&", "&H28&", 14, pop)
    T(360, 870, 40, "&H30E0FF&", "レイの次の一手は？", CHOICE, HANBUN + 0.6, 15, pop, 4)
    T(360, 950, 44, "&HFFFFFF&", "A　カーテンをしめる", CHOICE + 0.2, HANBUN + 0.6, 15, pop, 4)
    T(360, 1030, 44, "&HFFFFFF&", "B　肉まんを半分に", CHOICE + 0.35, HANBUN, 15, pop, 4)
    T(360, 1030, 50, "&H30E0FF&", "B　肉まんを半分に", HANBUN, HANBUN + 0.6, 16, pop, 5)
    # ---- 反撃：半分に、しておきます（接客技⑳）。中身は画面のカード（小物には書かない）
    T(360, 700, 96, "&H30E0FF&", "COUNTER", HANBUN + 0.1, HANBUN + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(HANBUN + 0.1, KO - 0.05, "接客技⑳", "半分に、しておきます", "&HFFC060&")
    C0, C1 = HIT1 - 0.35, KO + 0.3
    S(C0, C1, rect(110, 900, 610, 1190), "&HF4F6F6&", "&H00&", 14, pop)
    S(C0, C1, rect(110, 900, 610, 960), "&H405060&", "&H00&", 15, pop)
    T(360, 930, 32, "&HFFFFFF&", "月の満ち欠け", C0, C1, 16, pop, 0)
    rows = [("1　ぱかっ（半分に）", "&H202020&", HIT1), ("2　半月（はんげつ）", "&H202020&", HIT2), ("3　しゅるる（もどる）", "&H2020C0&", HIT3)]
    for k, (txt, col, h) in enumerate(rows):
        T(360, 1005 + 62 * k, 40, col, txt, h, C1, 16, pop, 0)
        flash(h, "&HC0F0FF&"); dmg(430, 130, "-33" if k < 2 else "-34", h, "&H30E0FF&")
        T(600, 260, 44, "&H30E0FF&", "%d HIT" % (k + 1), h, (rows[k + 1][2] if k < 2 else KO + 1.0), 17, pop + r"\i1", 5)
    T(360, 560, 190, "&H2020F0&", "K.O.", KO + 0.15, KO + 1.1, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")   # 人にもどる絵の0.15秒あと
    # ---- レシート（絶対事項）
    R0, R1 = RECEIPT, TAG - 0.15
    S(R0, R1, rect(150, 70, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    y = 120
    for k, (txt, fs, col) in enumerate(RECEIPT_ROWS):
        t0 = R0 + 0.35 + 0.12 * k
        E(t0, R1, "count", r"{\an5\pos(360,%d)\fs%d\c%s\bord0\fad(80,200)}%s" % (y, fs, col, txt), 14)
        y += {36: 50, 22: 42, 26: 52, 42: 66, 28: 56}[fs]
    # ---- §19 C2：決め台詞のあと「A と B、どっちだと思った？」（答えは本編の B）
    S(TAG + 0.9, NEXT - 0.05, rect(40, 965, 680, 1060), "&H000000&", "&H30&", 14, pop)
    T(360, 1012, 42, "&H30E0FF&", "A と B、どっちだと思った？", TAG + 0.9, NEXT - 0.05, 15, pop, 4)
    # ---- §19 F1＋F2：次の客の影（決め台詞のあと）。予告カードは一番下（ドアの外の影にかけない）
    S(NEXT, END, rect(40, 920, 680, 1235), "&H000000&", "&H30&", 14, pop)
    T(360, 975, 44, "&HE0E0FF&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 1050, 44, "&HFFFFFF&", "包帯をたらして、歩いてくる客", NEXT + 0.2, END, 15, pop, 5)
    T(360, 1125, 36, "&H30E0FF&", "ヒント：ぐるぐる巻き", NEXT + 0.6, END, 15, r"\fad(150,0)", 3)
    T(360, 1190, 32, "&HFFFFFF&", "当てた人は、次の話で紹介します", NEXT + 0.9, END, 15, r"\fad(150,0)", 3)   # 絶対事項（毎話）
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1130 if st_ >= TAG - 0.01 else 1060   # 決め台詞：C2 の文字（その上）と重ねない
        if st_ >= TAG - 0.01: en = min(en, NEXT - 0.05)   # 予告カードの下に透けて残らないよう、予告の前に消す
        if HIT1 - 0.4 <= st_ < KO + 0.3 or CHOICE <= st_ < HANBUN - 0.01: y_ = 760                        # 満ち欠けのカード（下）と重ねない
        if HANBUN - 0.01 <= st_ < HANBUN + 0.7: y_, en = 1185, min(en, C0)   # 上の COUNTER と重ねない。本能のカードが出る前に消す
        # 止めた絵はレイのアップなので、字幕に名前はつけない
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, NEXT, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud = K11.tone, K11.sweep, K11.bigthud
def mx(*a):
    out = np.zeros(max(len(x) for x in a))
    for x in a: out[:len(x)] += x
    return out
def printer(sec=0.8):
    tt = R.tt(sec); return R.bp(R.noise(sec), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt))) * 0.4 * np.minimum(1, (sec - tt) / 0.05)
def pon(f=900):
    """ぽわん（化ける・もどる）"""
    return mx(tone(f, 0.25, 0.08) * 0.3, tone(f * 1.5, 0.25, 0.06) * 0.15)
def howl(sec=1.4, f0=320, f1=620, f2=420):
    """アオーン（声の下に重ねる、遠ぼえの響き）"""
    tt = R.tt(sec); u = tt / sec
    f = np.where(u < 0.3, f0 + (f1 - f0) * u / 0.3, f1 + (f2 - f1) * (u - 0.3) / 0.7) * (1 + 0.02 * np.sin(2 * np.pi * 6 * tt))
    ph = 2 * np.pi * np.cumsum(f) / SR
    env = np.minimum(1, tt / 0.12) * np.minimum(1, (sec - tt) / 0.4)
    return (np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.15 * np.sin(3 * ph)) * env * 0.35
def growl(sec=0.8):
    """ガルル（低いうなり）"""
    tt = R.tt(sec); return R.lp(R.noise(sec), 400) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 32 * tt))) * 1.6 * np.minimum(1, (sec - tt) / 0.1)
def clunk():
    """物が、ごとん"""
    return mx(R.lp(R.kick(180, 90, 0.12, 0.03), 1500) * 0.8, tone(1500, 0.12, 0.03) * 0.15)
def split():
    """ぱかっ（肉まんを割る。やわらかい音）"""
    return mx(R.lp(R.noise(0.12), 2500) * np.linspace(1, 0, R.n_(0.12)) * 0.7, tone(520, 0.15, 0.04) * 0.3)
def shrink(sec=0.6):
    """しゅるる（毛がひっこむ）"""
    return mx(K11.sweep(1400, 300, sec) * 0.25, R.bp(R.noise(sec), 2000, 6000) * np.linspace(1, 0, R.n_(sec)) * 0.3)
def bgm():
    t = 0.0                                                            # 冒頭：しずかな深夜（ゆっくりのチップ）
    mel0 = ["A3", "C4", "E4", "A4", "G4", "E4", "C4", "E4"]; k = 0
    while t < HENSHIN - 0.2:
        add(B.chip(B.nf(mel0[k % len(mel0)]), 0.14, 0.5), t, 0.03)
        if k % 2 == 0: add(R.lp(R.kick(90, 55, 0.16, 0.05), 700), t, 0.07)
        t += 0.32; k += 1
    beat = 60 / 160; t = FIGHT; k = 0                                  # バトル：あらあらしい
    while t < CHOICE - 0.1:
        add(R.lp(R.kick(110, 55, 0.16, 0.05), 900), t, 0.12 if k % 2 == 0 else 0.06)
        add(B.chip(B.nf(["A4", "C5", "E5", "D5", "C5", "B4"][k % 6]), 0.1, 0.3), t, 0.03)
        t += beat; k += 1
    t = CHOICE + 0.1                                                   # 2択：止まる（チクタク）
    while t < HANBUN - 0.1:
        add(tone(1800, 0.05, 0.01) * 0.3, t, 0.3); t += 0.3
    t = HANBUN + 0.2                                                   # 反撃：しずかに
    while t < KO - 0.2:
        add(B.pad([B.nf(n) for n in ("A2", "C3", "E3", "G3")], 1.0, 900), t, 0.035); t += 0.9
    t = KO + 0.3; k = 0                                                # 人にもどる：ほっこり（オルゴール）
    mel = ["E5", "C5", "A4", "C5", "E5", "G5", "E5", "D5"]
    while t < TAG - 0.8:
        add(B.music_box(B.nf(mel[k % len(mel)]), 1.4), t, 0.045); t += 0.45; k += 1

def build_sfx():
    bgm()
    add(growl(0.6), 0.05, 0.25)                                                         # 0秒目：低いうなり（人のすがたのまま）
    add(pon(500), NIKU + 0.4, 0.3)                                                      # 肉まんを見せる
    add(K11.sweep(200, 900, 0.9) * 0.4, HENSHIN - 0.2, 0.4); add(K.hit(1.0), HENSHIN + 0.05, 0.35)   # 変身
    add(howl(1.2), HENSHIN + 0.05, 0.25)
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(howl(1.6, 300, 700, 380), HOWL + 0.1, 0.4)                                      # 遠ぼえ
    for k in range(9): add(clunk(), HOWL + 0.5 + 0.07 * k, 0.35, 0.4 * (-1) ** k)      # 棚から物が落ちる
    add(K.hit(1.2), D1, 0.4)
    add(growl(0.7), CLAW + 0.05, 0.4)
    for k in range(3): add(K.whoosh(0.18), CLAW + 0.3 + 0.12 * k, 0.4, 0.5 * (-1) ** k)   # 三日月ひっかき
    add(K.hit(1.2), D2, 0.4)
    add(pon(700), HANBUN + 0.1, 0.4)
    add(split(), HIT1, 0.7); add(K.hit(1.0), HIT1, 0.3)
    add(K.hit(1.0), HIT2, 0.3); add(tone(1320, 0.5, 0.2) * 0.4, HIT2, 0.3)
    add(K.hit(1.0), HIT3, 0.3); add(shrink(0.6), HIT3, 0.6)
    add(bigthud(), KO, 0.3); add(K11.ko_bell(), KO, 0.3); add(pon(600), KO + 0.05, 0.4)
    add(printer(0.8), RECEIPT + 0.3, 0.5); add(printer(0.6), RECEIPT + 1.2, 0.4)

def gap_check(voice, lines):
    """台詞の途中に 0.5秒以上の無音（途切れ。読点の間は0.4秒台まで出るので0.5秒から）があれば、その台詞を返す（第26話の「急いでんだよ」の反省）"""
    bad = []
    env = np.abs(voice).max(axis=1) if voice.ndim == 2 else np.abs(voice)
    w = int(SR * 0.02)
    for st_, en, text, _, _, who in lines:
        seg = env[R.n_(st_):R.n_(en)]
        if len(seg) < w * 4: continue
        fr = np.array([seg[i:i + w].max() for i in range(0, len(seg) - w, w)])
        on = np.where(fr > 0.02)[0]
        if len(on) < 2: bad.append((st_, text, "無音")); continue
        inner = fr[on[0]:on[-1] + 1] <= 0.02
        run = mxrun = 0
        for v in inner:
            run = run + 1 if v else 0; mxrun = max(mxrun, run)
        if mxrun * 0.02 >= 0.5: bad.append((st_, text, "途中の無音 %.2f秒" % (mxrun * 0.02)))
    return bad

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    last_end = max(l[1] for l in R.LINES)
    assert len(voice) >= R.n_(last_end + 0.1), "声のファイルが短い（%.2f秒 < 最後の台詞 %.2f秒）：--voice で作り直す" % (len(voice) / SR, last_end)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    # 決め台詞のあとの音は、共通の処理で消されないよう後から足す（第19話の反省）
    add(tone(880, 0.8, 0.15), NEXT + 0.1, 0.15)
    for k in range(4): add(R.lp(R.kick(70, 45, 0.2, 0.06), 500) * 0.6, NEXT + 0.6 + 0.55 * k, 0.3, 0.2)   # ずる…ずる…（ゆっくりした足音）
    add(tone(110, 2.0, 1.5) * 0.5, NEXT + 0.3, 0.3)                                         # ひくい、ぶうん
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb35_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb35_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep35.mp4")
    src = os.path.join(HERE, "frames_KB35_post" if os.path.isdir(os.path.join(HERE, "frames_KB35_post")) else "frames_KB35", "%04d.png")
    if HOLD:
        cuts = [0.0] + [a for a, _ in HOLDS]; n = len(cuts)
        hold = "[0:v]split=%d%s;" % (n, "".join("[h%d]" % i for i in range(n)))
        for i in range(n):
            tr = "trim=start=%.4f" % cuts[i] + (":end=%.4f" % cuts[i + 1] if i + 1 < n else "")
            pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % HOLDS[i][1] if i + 1 < n else ""
            hold += "[h%d]%s,setpts=PTS-STARTPTS%s[g%d];" % (i, tr, pad, i)
        hold += "".join("[g%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0[s];[s]" % n
    else: hold = "[0:v]"
    fc = hold + "tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb35_ui.ass" + ("[u0]" if OVER else "[v]")
    ins = []
    for k, (png, x, y, t0, t1) in enumerate(OVER):
        ins += ["-loop", "1", "-i", png]
        fc += ";[u%d][%d:v]overlay=x=%d-overlay_w/2:y=%d-overlay_h/2:enable='between(t,%.3f,%.3f)'%s" % (k, k + 2, x * 1.5, y * 1.5, t0, t1, "[u%d]" % (k + 1) if k + 1 < len(OVER) else "[v]")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav] + ins + [
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.68:level=false,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)

def main():
    if "--voice" in sys.argv:
        R.build_voice()
        bad = gap_check(R.MIX, R.LINES)
        for b in bad: print("GAP", *b)
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON, "GAP なし" if not bad else "GAP あり：作り直す"); return
    render_mp4()

if __name__ == "__main__":
    main()
