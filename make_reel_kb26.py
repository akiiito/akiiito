"""
make_reel_kb26.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第26話「シフトに、入ってません」（ぬらりひょん）
  1) --voice で声（kb26_voice.npy / kb26_lines.json）
  2) create_kb26.py → post_kb6.py --src frames_KB26 --dst frames_KB26_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep26.mp4（--ui なら音と字幕だけ）
  型F 日常の異常（1コマ目からレジの奥に、ぬらりひょん）。感情の柱 L0。§19 C1＋F1・F2・F3・F4。
  冒頭で第25話の予告（ターボババア）を回収。絶対事項：バトル・レシート（3.5秒以上）・予告の「当てた人は、次の話で紹介します」。
  当てた人：環境変数 KB26_WINNERS（ユーザーに聞いた名前。いなければ「なし」）。未設定のまま本番は作らない（作らない・推測しない）。
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB26 as LINES0
from kb26_timing import *
import kb26_timing as TM
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
TAIL = 0.0
# 第25話の予告（ターボババア）を当てた人（ユーザーに聞いて入れる。作らない）
WINNERS = os.environ.get("KB26_WINNERS")
NONE_WIN = WINNERS in ("なし", "")
if WINNERS is None and "--voice" not in sys.argv and "--ui" not in sys.argv:
    sys.exit("KB26_WINNERS が未設定：第25話の予告を当てた人をユーザーに聞いて入れる（いなければ「なし」）")
# 絵を止める所（描いた絵の時刻, 秒数）：当てた人がいれば、ババアの最初の台詞のあと 1.6秒止めて、レイの声で一言返す
HOLDS = [(2.3, 1.6)] if (WINNERS and not NONE_WIN) else []
def sh(t): return t + sum(h for a, h in HOLDS if t >= a)
for _k in [k for k in dir(TM) if k.isupper()]:
    globals()[_k] = sh(getattr(TM, _k))
DUR = END
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
HOLD = bool(HOLDS); HOLD_AT = HOLDS[0][0] if HOLD else 0.0
HOLD_LINES = [(HOLD_AT + 0.3, HOLD_AT + 1.45, "…よく、\\N見てますね", "よく、みてますね", "normal", "rei")] if HOLD else []
NURA_VOICE = int(os.environ.get("NURA_VOICE", "1310138977"))       # 阿井田 茂 Calm：ゆったり、主人づら
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "baba": (1717361474, 1717361474, -0.07, 1.2, 1.45),     # ターボババア（第21話と同じ）
    "nura": (NURA_VOICE, NURA_VOICE, -0.02, 0.86, 0.8),     # ぬらりひょん：ゆっくり・落ちついて
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "baba": (0, 0, 1.15, 0.03), "nura": (0, 0, 1.1, 0.05)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = sorted([(sh(a), sh(b)) + tuple(r) for a, b, *r in LINES0] + HOLD_LINES, key=lambda l: l[0])
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("のり弁", "のりべん"), ("店長", "てんちょう"), ("確認", "かくにん"), ("温めません", "あたためません")]
R.VV_READ += [("急いで", "いそいで"), ("知らない", "しらない"), ("顔", "かお"), ("帰った", "かえった"), ("3時", "さんじ"), ("深夜", "しんや")]
VOICE_NPY = os.path.join(HERE, "kb26_voice.npy"); LINES_JSON = os.path.join(HERE, "kb26_lines.json")
if HOLD:   # 止めを入れた版の声は別ファイル（描画用の kb26_lines.json を変えない）
    VOICE_NPY = os.path.join(HERE, "kb26_reel_voice.npy"); LINES_JSON = os.path.join(HERE, "kb26_reel_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: baba,{f},70,&H00F0B0E0,&H00F0B0E0,&H00502050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: nura,{f},70,&H00B0D8F0,&H00B0D8F0,&H00203040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：ぬらりひょん × レイ（絶対事項：毎話バトル）
FIGHT = TEN - 0.3; HUD0 = FIGHT - 0.6; HUD_END = KAE - 0.1
GLIDE_END = TEN + 1.3
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_nura(t):
    return 100 - 33 * ramp(t, HIT1, 0.3) - 33 * ramp(t, HIT2, 0.3) - 34 * ramp(t, HIT3, 0.3)
def hp_rei(t):
    return 100 - 30 * ramp(t, GLIDE_END, 0.3) - 35 * ramp(t, CHA + 1.3, 0.3)

# ---- レシート（絶対事項）：K.O. のあと、決め台詞の前。表示 3.5秒以上・全行そろって 2.5秒以上
RECEIPT_ROWS = [("深夜2時のコンビニ", 36, "&H202020&"), ("2:47　担当 レイ", 22, "&H404040&"),
                ("のり弁（温めなし）　¥480", 26, "&H202020&"), ("お茶（勝手に）×1　 ¥150", 26, "&H202020&"),
                ("店長の名札　　　　 返却", 26, "&H202020&"), ("――――――――――――", 22, "&H606060&"),
                ("合計　¥630", 42, "&H202020&"), ("お支払い　ターボババア", 28, "&H202020&"),
                ("次回シフト 3:00〜 ぬらりひょん", 28, "&H2020C0&")]
RECEIPT_SHOW = (4.05, 2.74)
assert abs(RECEIPT_SHOW[0] - ((TAG - 0.15) - RECEIPT)) < 0.02 and abs(RECEIPT_SHOW[1] - ((TAG - 0.15) - (RECEIPT + 0.35 + 0.12 * 8))) < 0.02, "RECEIPT_SHOW を実際の時刻に合わせる"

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
    def emove(t0, t1, small, name):
        S(t0, t1, para(100, 470, 720, 580, 30), "&H302010&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,495,690,495,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an6\move(1020,545,690,545,0,120)\fs%d\c&HB0D8F0&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(560 / max(1, len(name)))), name), 13)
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
    # ---- 冒頭：見出し → 前回の答え（第25話の予告の回収）
    A0 = 1.95
    S(0.0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, A0, 11, "", 5)
    T(360, 200, 56, "&HF0B0E0&", "あの客がまた来た", 0.0, A0, 11, "", 6, "&H502050&")
    A1 = SHIRA - 0.1
    S(A0, A1, rect(30, 60, 690, 330), "&H000000&", "&H28&", 14, pop)
    T(360, 108, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", A0, A1, 15, pop, 3)
    T(360, 175, 64, "&HF0B0E0&", "ターボババア", A0 + 0.3, A1, 15, pop, 6, "&H502050&")
    if NONE_WIN:   # 当てた人がいない（ユーザー確認）
        T(360, 250, 34, "&HFFFFFF&", "当てた人：なし", A0 + 0.7, A1, 15, pop, 4)
        T(360, 300, 24, "&HC0C0C0&", "次の公開までに当てた人は、動画で紹介します", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    else:
        T(360, 250, 32 if len(WINNERS) > 16 else 38, "&HFFFFFF&", "当てた人：" + WINNERS, A0 + 0.7, A1, 15, pop, 4)
        T(360, 300, 28, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    NOTE(360, 1200, "※ぬらりひょん＝勝手に上がりこむ妖怪", IRA + 0.3, TEN - 0.1, 30)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_nura, HUD0, HUD_END, "&HB0D8F0&")
    T(130, 86, 24, "&HB0D8F0&", "ぬらりひょん", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "いつの間にかレジにいた客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(TEN + 0.4, KAO - 0.1, "ぬらりひょんの技", "いつの間にか店長")
    flash(GLIDE_END, "&HD0E0F0&"); dmg(470, 200, "-30", GLIDE_END)
    emove(CHA + 0.2, SHIFT - 0.1, "ぬらりひょんの技", "勝手にお茶")
    flash(CHA + 1.3, "&HC0E0C0&"); dmg(470, 200, "-35", CHA + 1.3)
    T(360, 660, 90, "&H3030FF&", "PINCH", CHA + 1.5, SHIFT - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    # ---- 反撃：シフト表の確認（接客技⑪）。シフト表の文字は画面のカード（小物には書かない）
    T(360, 700, 96, "&H30E0FF&", "COUNTER", SHIFT, SHIFT + 0.8, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(SHIFT, KO - 0.05, "接客技⑪", "シフト表の確認", "&HFFC060&")
    C0, C1 = HIT1 - 0.35, KO + 0.3
    S(C0, C1, rect(110, 600, 610, 930), "&HF4F6F6&", "&H00&", 14, pop)
    S(C0, C1, rect(110, 600, 610, 660), "&H405060&", "&H00&", 15, pop)
    T(360, 630, 32, "&HFFFFFF&", "シフト表　深夜", C0, C1, 16, pop, 0)
    rows = [("2:00〜　レイ", "&H202020&", HIT1), ("2:00〜　シン", "&H202020&", HIT2), ("店長　　不在", "&H2020C0&", HIT3)]
    for k, (txt, col, h) in enumerate(rows):
        T(360, 710 + 75 * k, 44, col, txt, h, C1, 16, pop, 0)
        flash(h); dmg(430, 130, "-33" if k < 2 else "-34", h, "&H30E0FF&")
        T(600, 260, 44, "&H30E0FF&", "%d HIT" % (k + 1), h, (rows[k + 1][2] if k < 2 else KO + 1.0), 17, pop + r"\i1", 5)
    T(360, 900, 30, "&H2020C0&", "ぬらりひょん：名前なし", HIT3 + 0.3, C1, 16, r"\fad(100,0)", 0)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    # ---- レシート（絶対事項）
    R0, R1 = RECEIPT, TAG - 0.15
    S(R0, R1, rect(150, 70, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    y = 120
    for k, (txt, fs, col) in enumerate(RECEIPT_ROWS):
        t0 = R0 + 0.35 + 0.12 * k
        E(t0, R1, "count", r"{\an5\pos(360,%d)\fs%d\c%s\bord0\fad(80,200)}%s" % (y, fs, col, txt), 14)
        y += {36: 50, 22: 42, 26: 52, 42: 66, 28: 56}[fs]
    # ---- §19 F1＋F2：次の客の影（決め台詞のあと）
    S(NEXT, END, rect(40, 200, 680, 515), "&H000000&", "&H30&", 14, pop)
    T(360, 255, 44, "&HE0E0FF&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 330, 54, "&HFFFFFF&", "ひらひら、飛んでくる客", NEXT + 0.2, END, 15, pop, 5)
    T(360, 405, 36, "&H30E0FF&", "ヒント：布", NEXT + 0.6, END, 15, r"\fad(150,0)", 3)
    T(360, 470, 32, "&HFFFFFF&", "当てた人は、次の話で紹介します", NEXT + 0.9, END, 15, r"\fad(150,0)", 3)   # 絶対事項（毎話）
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        if HOLD and who == "rei" and HOLD_AT <= st_ < HOLD_AT + 1.6: text = "（レイ）" + text   # ババアが映っている中のレイの声（字幕だけに名前）
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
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
def crash():
    """自動ドアをぶちぬく音"""
    return mx(R.lp(R.kick(90, 40, 0.5, 0.12), 800) * 1.2, R.bp(R.noise(0.6), 2000, 9000) * R.dec(0.6, 0.12) * 0.7)
def slurp(sec=0.7):
    """お茶をすする音"""
    tt = R.tt(sec); return R.bp(R.noise(sec), 600, 2500) * (0.5 + 0.5 * np.sin(2 * np.pi * 7 * tt)) * np.minimum(1, np.minimum(tt / 0.1, (sec - tt) / 0.2)) * 0.35
def glide(sec=0.8):
    """ぬらり：低い、すべる音"""
    tt = R.tt(sec); f = 140 + 60 * tt / sec
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, np.minimum(tt / 0.15, (sec - tt) / 0.3)) * 0.35
def paper():
    return R.bp(R.noise(0.18), 2500, 8000) * R.dec(0.18, 0.05) * 0.5
def flutter(add_, t0, t1):
    t = t0; k = 0
    while t < t1:
        add_(R.bp(R.noise(0.08), 900, 3500) * R.dec(0.08, 0.03) * 0.3, t, 0.12, 0.2 * (-1) ** k); t += 0.11; k += 1
def bgm():
    beat = 60 / 168; t = 0.0; k = 0                                    # 冒頭：ターボババアのせわしない電子音
    while t < SHIRA - 0.2:
        add(B.chip(B.nf(["E5", "G5", "A5", "G5", "E5", "D5", "C5", "D5"][k % 8]), 0.08, 0.5), t, 0.03)
        if k % 2 == 0: add(R.lp(R.kick(120, 60, 0.12, 0.04), 1200), t, 0.08)
        t += beat / 2; k += 1
    t = SHIRA; k = 0                                                   # 知らないじいさん：低い和音（ぞっと）
    while t < FIGHT - 0.1:
        add(B.pad([B.nf(n) for n in ("C2", "F#2", "C3")], 2.2, 500), t, 0.07); t += 2.0; k += 1
    beat = 60 / 140; t = FIGHT; k = 0                                  # バトル：のんびりした拍子木＋電子音（主人づら）
    while t < SHIFT - 0.05:
        if k % 2 == 0: add(R.bp(R.kick(900, 700, 0.05, 0.01), 500, 4000) * 0.6, t, 0.12)
        add(B.chip(B.nf(["D3", "D3", "F3", "G#2"][(k // 2) % 4]), 0.14, 0.45), t, 0.045)
        t += beat; k += 1
    beat = 60 / 150; t = SHIFT; k = 0                                  # 反撃：てきぱき
    while t < KO - 0.2:
        add(B.chip(B.nf(["A4", "C5", "E5", "C5"][k % 4]), 0.09, 0.3), t, 0.035)
        if k % 2 == 0: add(R.lp(R.kick(110, 55, 0.2, 0.06), 1000), t, 0.12)
        t += beat; k += 1
    t = KO + 0.9                                                       # K.O. のあと：低い和音（また来る気配）
    while t < TAG - 0.8:
        add(B.pad([B.nf(n) for n in ("A1", "E2", "A#2")], 2.6, 450), t, 0.06); t += 2.4
    B.lofi_drums(add, RECEIPT, TAG - 0.8, 84, 0.6)

def build_sfx():
    bgm()
    add(K11.pinpon() * 0.6, 0.0, 0.35); add(crash(), 0.05, 0.5); add(K.whoosh(0.5), 0.0, 0.45)   # ぶちぬいて来店
    add(K.whoosh(0.25), NORI + 0.1, 0.25)                                                      # のり弁を、すっと
    add(tone(330, 0.5, 0.2), SHIRA + 0.2, 0.2); add(tone(311, 0.7, 0.2), SHIRA + 0.6, 0.2)    # ぞっと
    add(slurp(), IRA - 0.9, 0.35)
    add(K11.pinpon() * 0.5, DARE - 0.2, 0.3); add(K.whoosh(0.5), DARE - 0.1, 0.45)            # ババア、走って帰る
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(glide(0.7), TEN + 0.6, 0.45); add(K.hit(1.3), GLIDE_END, 0.45)
    add(slurp(0.9), CHA + 1.0, 0.45); add(K.hit(1.2), CHA + 1.3, 0.4)
    add(paper(), SHIFT + 0.1, 0.4)
    for h in (HIT1, HIT2, HIT3):
        add(K.whoosh(0.2, 300, 3000), h - 0.2, 0.2); add(K.hit(1.1), h, 0.4); add(paper(), h, 0.3)
    add(bigthud(), KO, 0.4); add(K11.ko_bell(), KO, 0.3)
    add(glide(1.6), NURA, 0.45); add(K11.pinpon() * 0.5, NURA + 1.1, 0.3)
    add(printer(0.8), RECEIPT + 0.3, 0.5); add(printer(0.6), RECEIPT + 1.2, 0.4)

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    # ババアの「のり弁！急いでんだよ！」は、新しく作ると「のり弁！」のあとに0.6秒の間があき、
    # 声もおかしくなった（ユーザー指摘）。第21話と同じ台詞なので、第21話の声（0.25〜1.6秒）をそのまま使う
    a, b = R.n_(0.25), R.n_(2.28)
    voice[a:b] = 0
    v21 = np.load(os.path.join(HERE, "kb21_voice.npy"))[R.n_(0.25):R.n_(1.6)]
    voice[a:a + len(v21)] = v21
    last_end = max(l[1] for l in R.LINES)
    assert len(voice) >= R.n_(last_end + 0.1), "声のファイルが短い（%.2f秒 < 最後の台詞 %.2f秒）：--voice で作り直す" % (len(voice) / SR, last_end)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    # 決め台詞のあとの音は、共通の処理で消されないよう後から足す（第19話の反省）
    add(tone(880, 0.8, 0.15), NEXT + 0.1, 0.15); flutter(add, NEXT + 0.2, END - 0.3)   # 予告：布がはためく音
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb26_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb26_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep26.mp4")
    src = os.path.join(HERE, "frames_KB26_post" if os.path.isdir(os.path.join(HERE, "frames_KB26_post")) else "frames_KB26", "%04d.png")
    if HOLD:
        cuts = [0.0] + [a for a, _ in HOLDS]; n = len(cuts)
        hold = "[0:v]split=%d%s;" % (n, "".join("[h%d]" % i for i in range(n)))
        for i in range(n):
            tr = "trim=start=%.4f" % cuts[i] + (":end=%.4f" % cuts[i + 1] if i + 1 < n else "")
            pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % HOLDS[i][1] if i + 1 < n else ""
            hold += "[h%d]%s,setpts=PTS-STARTPTS%s[g%d];" % (i, tr, pad, i)
        hold += "".join("[g%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0[s];[s]" % n
    else: hold = "[0:v]"
    fc = hold + "tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb26_ui.ass[v]"
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.68:level=false,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)

def main():
    if "--voice" in sys.argv:
        R.build_voice()
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON); return
    render_mp4()

if __name__ == "__main__":
    main()
