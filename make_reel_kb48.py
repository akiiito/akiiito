"""
make_reel_kb48.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第48話「半分、お持ちします」（子泣き爺）
  1) --voice で声（kb48_voice.npy / kb48_lines.json）。台詞の途中に0.5秒以上の無音があれば知らせる
  2) create_kb48.py → post_kb6.py --src frames_KB48 --dst frames_KB48_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep48.mp4（--ui なら音と字幕だけ）
  実験回（2026-12-31 ユーザー指示）：バトルUIなし（ROUND/HP/技/K.O. を出さない）の人情・共感／不思議。0秒目に、だっこした瞬間の異常な重さ（めりこむ・重さの表示）。
  数字：だっこ2秒で30kg → 80kg → 2人で40kgずつ → 0.5kg。50年ぶりのだっこ。品出し10ケース。BGMはすべてこのスクリプトで合成（第三者の曲は使わない）。
  絶対事項（残すもの）：レシート（3.5秒以上）・決め台詞・答えのカード（オチの直後）・予告の「当てた人は、次の話で紹介します」。
  当てた人：環境変数 KB48_WINNERS（ユーザーに聞いた名前。何人もいれば「／」で区切る。いなければ「なし」。確認前の仮版は「未確認」）。未設定のまま本番は作らない。
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB48 as LINES0
from kb48_timing import *
import kb48_timing as TM
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
TAIL = 0.0
# 第47話の予告（子泣き爺）を当てた人（ユーザーに聞いて入れる。作らない）
WINNERS = os.environ.get("KB48_WINNERS")
NONE_WIN = WINNERS in ("なし", "")
PENDING = WINNERS == "未確認"                   # 当てた人が未確認の仮版（公開不可）：「当てた人：確認中」＋透かし
SCOPE = os.environ.get("KB48_WIN_SCOPE", "")      # 確認できた媒体（全部確認ずみなら空）
NEUTRAL = os.environ.get("KB48_NEUTRAL", "0") == "1"   # 正解者なしでも「当てた人：なし」を出さない中立表示（ドミール指示 2026-12-30）
OUT = os.environ.get("KB48_OUT", "")              # 版の名前（hold／final_instagram …）。別名で書く
SUF = ("_" + OUT) if OUT else ""
V3 = "v3" in OUT   # v3（2027-01-02 本人の修正指示）：描きなおした絵（frames_KB48v3）。冒頭は黒帯で最初から画面をおおわない
V2 = "v2" in OUT or V3   # rules §22 の改修版（2027-01-01 本人指示「明日の朝のやつから」）：絵はそのまま、目標・ルール・制約の字幕と色の調整を足す。原版（hold）は変えない
if not OUT and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb_ep48.mp4")) and "--voice" not in sys.argv and "--ui" not in sys.argv:
    sys.exit("kb_ep48.mp4（保管版）がすでにある：上書きしない。KB48_OUT=hold か final_<媒体> をつける")
if WINNERS is None and "--voice" not in sys.argv and "--ui" not in sys.argv:
    sys.exit("KB48_WINNERS が未設定：第47話の予告を当てた人をユーザーに聞いて入れる（いなければ「なし」）")
# 前回の答えのカード（2026-12-30 14:37 本人の改善方針①）：冒頭ではなく、オチ（レシート）の直後で絵を止めて出す。毎回かならず出す。
# 当てた人あり：2.0秒止めて、レイの声で「…よく、見てますね」／確認中・中立・なし：1.5秒（答えだけ）
HAS_WIN = bool(WINNERS) and not NONE_WIN and not PENDING
CARD_H = TM.CARD_HOLD_WIN if HAS_WIN else TM.CARD_HOLD_NONE
WIN_HOLDS = [(TM.CARD_AT, CARD_H)]
# ゲーム紹介（2026-12-17 ユーザー指示「次の話にこのゲーム組み込んで」）：レシートのあと・決め台詞の前で絵を止め、スマホの中で実際のゲーム画面を見せる。
# 決め台詞のあと3秒以内に予告（§19 F1）を守るため、決め台詞の後ろではなく前に置く
GAME = os.environ.get("KB48_GAME", "0") == "1"   # 第39話はゲーム紹介なし（第36話で入れた）
GAME_AT, GAME_HOLD = TM.TAG - 0.15, 4.7   # 歩く場面2.58秒＋結果のレシート（キャラ診断）2.1秒
GAME_CLIP = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb48_game_clip.mp4")   # game/record_game_clip.js で録画
HOLDS = sorted(WIN_HOLDS + ([(GAME_AT, GAME_HOLD)] if GAME else []))
def sh(t): return t + sum(h for a, h in HOLDS if t >= a)
for _k in [k for k in dir(TM) if k.isupper() and isinstance(getattr(TM, k), (int, float))]:
    globals()[_k] = sh(getattr(TM, _k))
DUR = END
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
# 応援してくれた人（BOOTH「アニメにお名前をのせる」）：環境変数 KB48_SUPPORT（ユーザーに聞いた名前。「／」区切り。いなければ空）
SUPPORT = [w for w in os.environ.get("KB48_SUPPORT", "").split("／") if w]
HOLD = bool(HOLDS); HOLD_AT = TM.CARD_AT                 # 止めは1つだけ・その前に止めはない → 出来上がりの時刻も TM.CARD_AT
CD0, CD1 = HOLD_AT, HOLD_AT + CARD_H                       # 出来上がりの動画での、カードの時刻
HOLD_LINES = [(CD0 + 0.45, CD0 + 1.75, "…よく、\\N見てますね", "よく、みてますね", "normal", "rei")] if HAS_WIN else []
G1 = sh(GAME_AT); G0 = G1 - GAME_HOLD                    # 出来上がりの動画での、ゲーム紹介の時刻
if GAME: HOLD_LINES += [(G0 + 0.55, G0 + 1.9, "…この店、\\N歩けます", "このみせ、あるけます", "normal", "rei"),
                       (G0 + 2.75, G0 + 4.4, "…あなたは、\\Nどのキャラですか", "あなたは、どのきゃらですか", "normal", "rei")]
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.1, 0.7),         # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.38, 1.4),       # 新人くん：あわてる
    "kona": (1143949696, 1143949696, -0.04, 0.95, 1.15),   # 子泣き爺：第41話の小豆洗いと同じ声の型（低く、しわがれた、ゆっくり）
    "baby": (604166016, 604166016, 0.12, 1.1, 1.2),        # 泣き声「おぎゃあ」（字幕は出さない。擬音の文字で見せる）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "kona": (0, 0, 1.1, 0.03), "baby": (0, 0, 1.1, 0.03)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "半分お持ちします", "それおじいさんです"]
R.LINES = sorted([(sh(a), sh(b)) + tuple(r) for a, b, *r in LINES0] + HOLD_LINES, key=lambda l: l[0])
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("重っ", "おもっ"), ("50年", "ごじゅうねん"), ("半分", "はんぶん"), ("お持ち", "おもち"), ("品出し", "しなだし"), ("10ケース", "じゅっけーす")]
R.VV_READ += [("深夜", "しんや")]
VOICE_NPY = os.path.join(HERE, "kb48_voice.npy"); LINES_JSON = os.path.join(HERE, "kb48_lines.json")
if HOLD:   # 止めを入れた版の声は別ファイル（描画用の kb48_lines.json を変えない）
    VOICE_NPY = os.path.join(HERE, "kb48_reel_voice%s.npy" % SUF); LINES_JSON = os.path.join(HERE, "kb48_reel_lines%s.json" % SUF)

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kona,{f},70,&H00B0E0F0,&H00B0E0F0,&H00204060,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 実験回：バトルなし。重さの表示（だっこ中の重さ）
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def weight(t):
    if t < ZUSHI1: return "3kg"
    if t < ZUSHI2: return "%dkg" % round(12 + 12 * ramp(t, ZUSHI1, ZUSHI2 - ZUSHI1))
    if t < ZUSHI3: return "%dkg" % round(30 + 15 * ramp(t, ZUSHI2, ZUSHI3 - ZUSHI2))
    if t < ZUSHI4: return "%dkg" % round(55 + 17 * ramp(t, ZUSHI3, ZUSHI4 - ZUSHI3))
    if t < HALF: return "80kg"
    if t < KARU: return "40kg＋40kg"
    return "0.5kg"

# ---- レシート（絶対事項）：K.O. のあと、決め台詞の前。表示 3.5秒以上・全行そろって 2.5秒以上
RECEIPT_ROWS = [("深夜2時のコンビニ", 36, "&H202020&"), ("2:48　担当 レイ", 22, "&H404040&"),
                ("ご来店　みのを着たおじいさん 1名", 26, "&H202020&"), ("だっこ　1回（50年ぶり）　¥0", 26, "&H202020&"),
                ("いちばん重いとき　80kg", 26, "&H202020&"),
                ("合計　¥0", 42, "&H202020&"), ("お代　ちから 1人分", 28, "&H202020&"),
                ("シン　ちからもちに（朝まで）", 28, "&H2020C0&")]
RECEIPT_SHOW = (4.45, 3.26)
_last = RECEIPT + 0.35 + 0.12 * (len(RECEIPT_ROWS) - 1)
REC_END = G0 if GAME else CD0
assert abs(RECEIPT_SHOW[0] - (REC_END - RECEIPT)) < 0.02 and abs(RECEIPT_SHOW[1] - (REC_END - _last)) < 0.02, "RECEIPT_SHOW を実際の時刻に合わせる"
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
    path = os.path.join(HERE, "kb48_name%s.png" % SUF); out.save(path); return path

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
    # ---- 冒頭（改善方針①）：0〜1.6秒は怪異（泣く子をだっこしたら、ずしっと床にめりこむ）→ 1.6秒から具体的な数字（2秒で30kg）
    A0 = 1.6
    G0 = ZUSHI1 + 0.25 if V3 else 0.0
    S(G0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", G0, A0, 11, "", 5)
    if V2:   # §22-1：0〜1秒に異変＋具体的な目標
        T(360, 200, 50, "&H30E0FF&", "目標：泣きやむまで、だっこ", G0, A0, 11, "", 6, "&H003060&")
    else:
        T(360, 200, 52, "&HFFD8C0&", "泣いてる子を、だっこしたら", 0.0, A0, 11, "", 6, "&H483830&")
    A1 = REI1 + 1.0
    S(A0, A1, rect(0, 60, 720, 290), "&H000000&", "&H20&", 10, pop)
    T(360, 128, 56 if V2 else 62, "&HFFFFFF&", "ルール：泣くたび、重くなる" if V2 else "だっこ2秒で", A0, A1, 11, pop, 7)
    T(360, 225, 70, "&H30E0FF&", "2秒で、30kg!?" if V2 else "30kg!?", A0 + 0.15, A1, 11, pop, 8, "&H000060&")
    if V2:   # §22-3：5〜7秒の新しい制約（おろせない）／§22-4：中盤の難化（ひざまで）。数字は重さの表示と同じ
        for a_, b_, txt in ((ZUSHI3, KONA1 - 0.05, "おろせない → 55kg!?"), (ZUSHI4, REI2 - 0.05, "80kg、ひざまで、めりこむ")):
            S(a_, b_, rect(0, 60, 720, 200), "&H000000&", "&H20&", 10, pop)
            T(360, 130, 56, "&H30E0FF&", txt, a_, b_, 11, pop, 7, "&H000060&")
    T(500, 560, 62, "&HFFFFFF&", "おぎゃあ", 0.0, ZUSHI1 + 0.2, 12, r"\i1\frz8\fad(0,100)", 5, "&H604030&")   # 擬音：泣き声
    for z in (ZUSHI1, ZUSHI2, ZUSHI3, ZUSHI4):   # ずしっ（めりこむ）
        T(250, 880, 96, "&HFFFFFF&", "ずしっ", z, z + 0.55, 12, pop + r"\i1\frz-8\fad(0,150)", 8, "&H202020&")
    # 重さの表示（バトルの HP のかわり。右のまん中：上の字幕・下の会話と重ねない）
    W0, W1 = 0.15, RECEIPT - 0.1
    S(W0, W1, rect(440, 330, 700, 470), "&H000000&", "&H30&", 10)
    T(570, 360, 24, "&HFFFFFF&", "だっこ中の重さ", W0, W1, 11, "", 2)
    t = W0; step = 1 / 12
    while t < W1 - 1e-6:
        u = min(W1, t + step); w = weight(t)
        col = "&H3030FF&" if (w.endswith("kg") and w[:-2].isdigit() and int(w[:-2]) >= 50) else ("&H80FF80&" if w == "0.5kg" else "&H30E0FF&")
        T(570, 425, 44 if "＋" in w else 60, col, w, t, u, 11, "", 5)
        t = u
    if V3:   # v3：ずしっ（重さが増える瞬間）に、重さの枠を白く光らせる
        for z in (ZUSHI1, ZUSHI2, ZUSHI3, ZUSHI4, HALF, KARU):
            S(z, z + 0.3, rect(440, 330, 700, 470), "&HFFFFFF&", "&H40&", 12, r"\fad(0,260)")
    T(560, 720, 80, "&HFFFFFF&", "ふわっ", KARU, KARU + 0.7, 12, pop + r"\i1\frz6\fad(0,150)", 6, "&H806020&")
    T(560, 760, 80, "&HFFFFFF&", "ひょいっ", CHIKARA, CHIKARA + 0.6, 12, pop + r"\i1\frz-6\fad(0,150)", 6, "&H204080&")
    # ---- 前回の答え＋当てた人（オチの直後・絵を止めたあいだ）。予告の回収は毎回かならず
    S(CD0, CD1, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 24, r"\fad(120,0)")
    S(CD0, CD1, rect(40, 330, 680, 860), "&H000000&", "&H18&", 25, pop)
    T(360, 390, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", CD0, CD1, 26, pop, 3)
    T(360, 480, 84, "&HB0E0F0&", "子泣き爺", CD0 + 0.1, CD1, 26, pop, 7, "&H204060&")
    T(360, 560, 28, "&HFFFFFF&", "（こなきじじい：だっこすると重くなる妖怪）", CD0 + 0.2, CD1, 26, r"\fad(120,0)", 2)
    if PENDING:   # 未確認：なしと書かない（仮版・公開不可）
        T(360, 660, 40, "&HFFFFFF&", "当てた人：確認中", CD0 + 0.3, CD1, 26, pop, 4)
        T(360, 720, 24, "&HC0C0C0&", "（仮版・公開不可：確認後に差し替え）", CD0 + 0.4, CD1, 26, r"\fad(150,0)", 2)
    elif NONE_WIN and (SCOPE or NEUTRAL):   # 中立の表示（2026-12-30／12-31 ドミール指示）：答え＋自然なお礼
        T(360, 660, 34, "&HFFFFFF&", "見てくれたみなさん、ありがとう", CD0 + 0.3, CD1, 26, pop, 4)
    elif NONE_WIN:   # 全媒体を確認して当てた人がいない
        T(360, 660, 40, "&HFFFFFF&", "当てた人：なし", CD0 + 0.3, CD1, 26, pop, 4)
    else:
        names = [w for w in WINNERS.split("／") if w]
        cong = "おめでとうございます" + ("（%s）" % SCOPE if SCOPE else "")
        if len(names) == 1 and has_emoji(WINNERS):   # 絵文字入りの名前 → 画像にして重ねる（ASS は色の絵文字を描けない）
            OVER.append((name_png("当てた人：" + WINNERS, 36 if len(WINNERS) > 16 else 44), 360, 660, CD0 + 0.3, CD1))
        elif len(names) == 1:
            T(360, 660, 36 if len(WINNERS) > 16 else 44, "&HFFFFFF&", "当てた人：" + WINNERS, CD0 + 0.3, CD1, 26, pop, 4)
        else:   # 何人もいるとき：2行に分ける
            T(360, 645, 34, "&HFFFFFF&", "当てた人：" + names[0], CD0 + 0.3, CD1, 26, pop, 4)
            T(360, 695, 34 if len("・".join(names[1:])) <= 26 else 26, "&HFFFFFF&", "・".join(names[1:]), CD0 + 0.3, CD1, 26, pop, 4)
        T(360, 770, 30 if not SCOPE else 24, "&HC0C0C0&", cong, CD0 + 0.5, CD1, 26, r"\fad(150,0)", 2)
    # ---- レシート（絶対事項）
    R0, R1 = RECEIPT, REC_END
    S(R0, R1, rect(150, 70, 570, 550), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    y = 120
    for k, (txt, fs, col) in enumerate(RECEIPT_ROWS):
        t0 = R0 + 0.35 + 0.12 * k
        E(t0, R1, "count", r"{\an5\pos(360,%d)\fs%d\c%s\bord0\fad(80,200)}%s" % (y, fs, col, txt), 14)
        y += {36: 50, 22: 42, 26: 52, 42: 66, 28: 56}[fs]
    # ---- ゲーム紹介：止めた絵を暗くして、まん中にスマホ（中に実際のゲーム画面を重ねる）
    if GAME:
        S(G0, G1, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 20, r"\fad(120,0)")
        T(360, 118, 58, "&H30E0FF&", "この店、実は遊べます", G0, G1, 22, pop, 5)
        T(360, 192, 34, "&HFFFFFF&", "ブラウザゲーム『深夜2時の夜勤』", G0 + 0.1, G1, 22, pop, 3)
        S(G0, G1, "m 158 238 b 158 226 168 216 180 216 l 540 216 b 552 216 562 226 562 238 l 562 890 b 562 902 552 912 540 912 l 180 912 b 168 912 158 902 158 890", "&H101010&", "&H00&", 21, r"\fad(120,0)")
        T(360, 962, 34, "&HFFFFFF&", "店を歩いて、異変をさがせ", G0 + 0.2, G0 + 2.58, 22, pop, 3)
        T(360, 962, 34, "&HFFFFFF&", "最後に、あなたを店のキャラでたとえます", G0 + 2.62, G1, 22, pop, 3)
        T(360, 1020, 40, "&H30E0FF&", "▶ プロフィールのリンクから", G0 + 0.3, G1, 22, pop, 4)
        T(360, 1068, 26, "&HFFFFFF&", "henna-sekai.github.io/2am-konbini", G0 + 0.3, G1, 22, pop, 2)
    # （§21④：決め台詞のあいだに問いを重ねない。コメントの仕掛けは予告の C1）
    # ---- 応援してくれた人（BOOTH）：上のほう（予告カード・C4 と重ねない）
    # ---- 最後に：ゲームのショップで応援できる（2026-12-20 ユーザー指示）。いちばん上（予告カード・C4 と重ねない）
    S(TAG + 0.2, END, rect(30, 50, 690, 185), "&H000000&", "&H40&", 14, pop)
    T(360, 90, 28, "&H30E0FF&", "インストール不要のゲーム『深夜2時の夜勤』", TAG + 0.2, END, 15, pop, 3)
    T(360, 145, 30, "&HFFFFFF&", "ショップから、作者を応援することもできます", TAG + 0.3, END, 15, pop, 3)
    if SUPPORT:
        S(TAG + 0.2, END, rect(60, 200, 660, 320), "&H000000&", "&H40&", 14, pop)
        T(360, 230, 26, "&H30E0FF&", "応援してくれた人", TAG + 0.2, END, 15, pop, 3)
        T(360, 285, 34 if len("・".join(SUPPORT)) <= 16 else 26, "&HFFFFFF&", "・".join(SUPPORT), TAG + 0.3, END, 15, pop, 4)
    # ---- §19 F1＋F2：次の客の影（決め台詞のあと）。予告カードは一番下（ドアの外の影にかけない）
    S(NEXT, END, rect(40, 880, 680, 1240), "&H000000&", "&H30&", 14, pop)
    T(360, 925, 40, "&HE0E0FF&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 990, 40, "&HFFFFFF&", "神社の木の上の、おばあさん", NEXT + 0.2, END, 15, pop, 5)
    T(360, 1055, 32, "&H30E0FF&", "ヒント①：上から、ぱらぱら ふってくる", NEXT + 0.5, END, 15, r"\fad(150,0)", 3)
    T(360, 1110, 32, "&H30E0FF&", "ヒント②：目に入ると、いたい", NEXT + 0.8, END, 15, r"\fad(150,0)", 3)
    T(360, 1190, 32, "&HFFFFFF&", "当てた人は、次の話で紹介します", NEXT + 1.1, END, 15, r"\fad(150,0)", 3)   # 絶対事項（毎話）
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1130 if st_ >= TAG - 0.01 else 1060   # 決め台詞：C4 の文字（その上）と重ねない
        if st_ >= TAG - 0.01: en = min(en, NEXT - 0.05)
        if who == "baby": continue                                       # 泣き声は擬音の文字で見せる（字幕にしない）
        if CD0 - 0.01 <= st_ < CD1: y_, en = 980, min(en, CD1 - 0.03)   # 前回の答えのカード（まん中）の下
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 27 if CD0 - 0.01 <= st_ < CD1 else (23 if (GAME and G0 - 0.01 <= st_ < G1) else 9))
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, NEXT, 16, r"\fad(200,0)", 2)
    if PENDING:   # 仮版の透かし（最初から最後まで）
        T(360, 640, 64, "&H3030FF&", "仮版・公開不可", 0.0, END + 1, 30, r"\frz25\alpha&H70&", 4, "&HFFFFFF&")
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
    """ぽわん"""
    return mx(tone(f, 0.25, 0.08) * 0.3, tone(f * 1.5, 0.25, 0.06) * 0.15)
def crack(seed=3):
    """ぴしっ（床にひび）"""
    r = np.random.RandomState(seed); return mx(*[np.concatenate([np.zeros(R.n_(0.02 * k + r.uniform(0, 0.01))), R.bp(R.noise(0.03), 2000, 8000) * r.uniform(0.4, 0.9)]) for k in range(6)]) * 0.6
def zushi():
    """ずしっ（重い・めりこむ）"""
    return mx(bigthud() * 0.9, R.lp(R.kick(70, 38, 0.35, 0.08), 400) * 0.8, crack())
def creak(sec=0.6):
    """ぎしっ（床がきしむ）"""
    tt = R.tt(sec); return np.sin(2 * np.pi * np.cumsum(180 + 60 * np.sin(2 * np.pi * 3 * tt)) / SR) * 0.15 * np.sin(np.pi * tt / sec) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 23 * tt)))
def sand(sec=0.5, seed=7):
    """ぱらぱら（砂）"""
    r = np.random.RandomState(seed); g = (r.rand(R.n_(sec)) > 0.993).astype(float)
    return np.convolve(g, R.bp(R.noise(0.01), 3000, 9000), "same")[:R.n_(sec)] * 0.9
def sparkle():
    """きらきら（ちから）"""
    return mx(*[np.concatenate([np.zeros(R.n_(0.07 * k)), tone(1568 * (1.0595 ** (2 * k)), 0.3, 0.06) * 0.25]) for k in range(6)])
def clunk():
    """ケース、ごとん"""
    return mx(R.lp(R.kick(160, 80, 0.12, 0.03), 1500) * 0.8, R.bp(R.noise(0.08), 600, 3000) * np.exp(-R.tt(0.08) * 30) * 0.4)
def bgm():
    t = 0.0; k = 0                                                     # 冒頭：あわてる、ちょこちょこ（このスクリプトで作ったメロディ）
    mel0 = ["C5", "D5", "C5", "A4", "G4", "A4", "C5", "D5"]
    while t < KONA1 - 0.3:
        add(B.chip(B.nf(mel0[k % len(mel0)]), 0.1, 0.4), t, 0.025)
        if k % 2 == 0: add(R.lp(R.kick(90, 55, 0.16, 0.05), 700), t, 0.06)
        t += 0.25; k += 1
    t = KONA1 - 0.1                                                    # 人情：しずかなパッド
    while t < KARU - 0.3:
        add(B.pad([B.nf(n) for n in ("F3", "A3", "C4", "E4")], 1.2, 900), t, 0.035); t += 1.1
    t = KARU; k = 0                                                    # ふわっ：オルゴール（このスクリプトで作ったメロディ）
    mel = ["C6", "G5", "E5", "G5", "A5", "G5", "E5", "D5", "C5", "E5", "G5", "C6"]
    while t < TAG - 0.8:
        add(B.music_box(B.nf(mel[k % len(mel)]), 1.4), t, 0.045); t += 0.42; k += 1
def build_sfx():
    bgm()
    for z in (ZUSHI1, ZUSHI2, ZUSHI3, ZUSHI4): add(zushi(), z, 0.5)                       # ずしっ（めりこむ）
    add(creak(0.7), ZUSHI3 + 0.4, 0.4); add(creak(0.7), ZUSHI4 + 0.4, 0.4)
    add(K.hit(0.8), PROB, 0.22)                                                         # 問題の字幕
    add(tone(1320, 0.35, 0.15) * 0.5, CD0 + 0.05, 0.3); add(tone(1760, 0.5, 0.2) * 0.4, CD0 + 0.2, 0.3)   # 前回の答えのカード：ぴろん
    add(pon(700), HALF, 0.35)                                                            # 半分（少し、かるく）
    add(K.whoosh(0.4), KARU, 0.4); add(pon(1300), KARU + 0.05, 0.4)                      # ふわっ
    add(sparkle(), GIFT, 0.4)                                                            # ちからの光
    add(printer(0.8), RECEIPT + 0.3, 0.5); add(printer(0.6), RECEIPT + 1.2, 0.4)
    add(K.whoosh(0.3), CHIKARA - 0.05, 0.35); add(clunk(), CHIKARA + 0.25, 0.4)          # ひょいっ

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
    for k in range(3): add(sand(0.5, 7 + k), NEXT + 0.7 + 0.55 * k, 0.35)                                 # ぱらぱら（上から、砂）
    add(tone(110, 2.0, 1.5) * 0.5, NEXT + 0.3, 0.3)                                         # ひくい、ぶうん
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb48_audio%s.wav" % SUF)
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb48_ui%s.ass" % SUF); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep48%s.mp4" % SUF)
    src = os.path.join(HERE, ("frames_KB48v3_post" if V3 else "frames_KB48_post") if os.path.isdir(os.path.join(HERE, "frames_KB48v3_post" if V3 else "frames_KB48_post")) else "frames_KB48", "%04d.png")
    if HOLD:
        cuts = [0.0] + [a for a, _ in HOLDS]; n = len(cuts)
        hold = "[0:v]split=%d%s;" % (n, "".join("[h%d]" % i for i in range(n)))
        for i in range(n):
            tr = "trim=start=%.4f" % cuts[i] + (":end=%.4f" % cuts[i + 1] if i + 1 < n else "")
            pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % HOLDS[i][1] if i + 1 < n else ""
            hold += "[h%d]%s,setpts=PTS-STARTPTS%s[g%d];" % (i, tr, pad, i)
        hold += "".join("[g%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0[s];[s]" % n
    else: hold = "[0:v]"
    GRADE = ("colorbalance=rs=-0.06:gs=0.02:bs=0.07:rm=-0.03:gm=0.02:bm=0.03:rh=0.03:gh=0.01:bh=-0.03,eq=contrast=1.05:saturation=1.05,vignette=PI/5," if (V2 and not V3) else ("vignette=PI/6," if V3 else ""))   # §22-8：青緑の影・暖色のハイライト・周辺を少し暗く（絵の上だけ）
    fc = hold + GRADE + "tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb48_ui%s.ass" % SUF + ("[u0]" if (OVER or GAME) else "[v]")
    ins = []
    if GAME:   # スマホの画面（ASS の 172..548 x 230..1044 → 1080x1920 で 576x1024 くらい）に、ゲームの録画を重ねる
        ins += ["-i", GAME_CLIP]; gi = 2
        fc += ";[%d:v]setpts=PTS-STARTPTS+%.3f/TB,scale=564:1002[gc];[u0][gc]overlay=x=258:y=345:eof_action=pass:enable='between(t,%.3f,%.3f)'%s" % (
            gi, G0, G0, G1, "[g0]" if OVER else "[v]")
        OVER_IN = "[g0]"; base = 3
    else:
        OVER_IN = "[u0]"; base = 2
    for k, (png, x, y, t0, t1) in enumerate(OVER):
        ins += ["-loop", "1", "-i", png]
        src_ = OVER_IN if k == 0 else "[u%d]" % k
        fc += ";%s[%d:v]overlay=x=%d-overlay_w/2:y=%d-overlay_h/2:enable='between(t,%.3f,%.3f)'%s" % (src_, k + base, x * 1.5, y * 1.5, t0, t1, "[u%d]" % (k + 1) if k + 1 < len(OVER) else "[v]")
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
