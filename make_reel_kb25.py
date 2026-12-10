"""
make_reel_kb25.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第25話「おじぎは、ていねいに」（河童）
  1) --voice で声（kb25_voice.npy / kb25_lines.json）
  2) create_kb25.py → post_kb6.py --src frames_KB25 --dst frames_KB25_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep25.mp4（--ui なら音と字幕だけ）
  型：C 接客一本（おじぎ）。感情の柱 L1。§19 C2（一時停止の2択）＋F1・F5（ターボババアの再来店の予告）・F3・F4。
  冒頭10秒で第24話の C1（次の客の影＝河童）を回収。絶対事項：バトル・レシート。制作シートは kb_eps/ep25.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB25 as LINES0
from kb25_timing import *
import kb25_timing as TM
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
# 第24話の C1 を当てた人（ユーザーに聞いて入れる。作らない）→ ユーザー回答：masashi6843・neko_216218（2人）
WINNERS = os.environ.get("KB25_WINNERS", "masashi6843、neko_216218")
# ---- 当てた人への一言（ユーザー指定「反応早いね」）：描き直さずに入れるため、絵を HOLD_AT で HOLD 秒止めて、
#      その間にレイの声を入れる。HOLD_AT 以降の時刻（台詞・効果音・UI）はすべて HOLD 秒うしろへずらす。
#      kb25_timing.py と kb25_lines.json は「描いた絵の時刻」のまま（create_kb25.py が読むので変えない）
# 絵を止める所（描いた絵の時刻, 秒数）。①冒頭：当てた人の紹介とレイの一言　②レシート：全部印字されたあと止めて、長く見せる
#   （ユーザー指示「レシートのシーンがちょっと短い」。止めた間に河童の一言を入れて、決め台詞の前の間を 0.4〜1.2秒に保つ）
HOLDS = ([(1.95, 2.0)] if WINNERS else []) + [(28.9, 2.5)]
def sh(t): return t + sum(h for a, h in HOLDS if t >= a)
for _k in [k for k in dir(TM) if k.isupper()]:
    globals()[_k] = sh(getattr(TM, _k))
DUR = END; R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2))
HOLD = bool(HOLDS); HOLD_AT = HOLDS[0][0]
# 完成動画でのレシートの表示（秒）：(降りてきてから消えるまで, 全行がそろってから消えるまで)。kb_check が確認する
RECEIPT_SHOW = (4.55, 3.24)
assert abs(RECEIPT_SHOW[0] - ((TAG - 0.15) - RECEIPT)) < 0.02 and abs(RECEIPT_SHOW[1] - ((TAG - 0.15) - (RECEIPT + 0.35 + 0.12 * 8))) < 0.02, "RECEIPT_SHOW を実際の時刻に合わせる"
HOLD_LINES = ([(1.95 + 0.45, 1.95 + 1.75, "…反応、\\N早いですね", "はんのう、はやいですね", "normal", "rei")] if WINNERS else []) \
    + [(sh(28.9) - 2.5 + 0.35, sh(28.9) - 2.5 + 2.2, "…あした、きゅうり、\\N取りに来ます", "あした、きゅうり、とりにきます", "normal", "kappa")]
KAPPA_VOICE = int(os.environ.get("KAPPA_VOICE", "606865152"))       # fumifumi（未使用の声）＝河童：やわらかく、ていねい
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "kappa": (KAPPA_VOICE, KAPPA_VOICE, 0.04, 0.95, 1.2),    # 河童：少し高く、ていねい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "kappa": (0, 0, 1.1, 0.06)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = [(sh(a), sh(b)) + tuple(r) for a, b, *r in LINES0] + HOLD_LINES
R.LINES.sort(key=lambda l: l[0])
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("河童", "かっぱ"), ("お冷", "おひや"), ("本日", "ほんじつ")]
R.VV_READ += [("深夜", "しんや"), ("売り切れ", "うりきれ"), ("強い", "つよい"), ("守って", "まもって"), ("お越し", "おこし")]
VOICE_NPY = os.path.join(HERE, "kb25_voice.npy"); LINES_JSON = os.path.join(HERE, "kb25_lines.json")
if HOLD:   # 止めを入れた版の声は別ファイル（描画用の kb25_lines.json を変えない）
    VOICE_NPY = os.path.join(HERE, "kb25_reel_voice.npy"); LINES_JSON = os.path.join(HERE, "kb25_reel_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kappa,{f},70,&H00B0FFC0,&H00B0FFC0,&H00204020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：河童 × レイ（絶対事項：毎話バトル）
HUD0 = SUMO - 0.8; FIGHT = SUMO - 0.2; HUD_END = MIZU - 0.1
SPILL = [OJI1 + 1.0, OJI2 + 1.0, OJI3 + 1.0, MATA - 0.25]
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_kap(t):
    return 100 - 33 * ramp(t, SPILL[0], 0.3) - 33 * ramp(t, SPILL[1], 0.3) - 34 * ramp(t, SPILL[2], 0.3)
def hp_rei(t):
    return 100 - 30 * ramp(t, HARI - 0.5, 0.3) - 35 * ramp(t, SHIRI + 1.3, 0.3)

# ---- レシート（絶対事項・第25話から）：K.O. のあと、決め台詞の前
RECEIPT_ROWS = [("深夜2時のコンビニ", 36, "&H202020&"), ("2:41　担当 レイ", 22, "&H404040&"),
                ("きゅうり　　　　 売り切れ", 26, "&H202020&"), ("お冷（お皿用）×2　 ¥0", 26, "&H202020&"),
                ("おじぎ ×4　　　　　 ¥0", 26, "&H202020&"), ("――――――――――――", 22, "&H606060&"),
                ("合計　¥0", 42, "&H202020&"), ("お支払い　川魚 1匹", 28, "&H202020&"),
                ("きゅうり 取り置き 1本（明日）", 28, "&H2020C0&")]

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
        S(t0, t1, para(100, 470, 720, 580, 30), "&H203000&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,495,690,495,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an6\move(1020,545,690,545,0,120)\fs%d\c&HB0FFC0&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(560 / max(1, len(name)))), name), 13)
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
    # ---- 冒頭：見出し（第24話の予告の回収）
    A0 = 1.95 if WINNERS else KYU
    S(0.0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, A0, 11, "", 5)
    T(360, 200, 60, "&HB0FFC0&", "河童が来た", 0.0, A0, 11, "", 6, "&H204020&")
    # ---- 前回の C1 の答え（当てた人：ユーザーに聞いた内容だけを出す）
    A1 = HUD0 - 0.05
    S(A0, A1, rect(30, 60, 690, 330), "&H000000&", "&H28&", 14, pop)
    T(360, 108, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", A0, A1, 15, pop, 3)
    T(360, 175, 64, "&HB0FFC0&", "河童", A0 + 0.3, A1, 15, pop, 6, "&H204020&")
    if WINNERS:
        T(360, 250, 32 if len(WINNERS) > 16 else 38, "&HFFFFFF&", "当てた人：" + WINNERS, A0 + 0.7, A1, 15, pop, 4)
        T(360, 300, 28, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_kap, HUD0, HUD_END, "&HB0FFC0&")
    T(112, 86, 26, "&HB0FFC0&", "河童", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "きゅうりを買いに来た客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(HARI - 0.9, SHIRI - 0.1, "河童の技", "はっけよい張り手")
    flash(HARI - 0.5, "&HC0FFC0&"); dmg(470, 200, "-30", HARI - 0.5)
    emove(SHIRI, STOP - 0.05, "河童の技", "尻子玉ぬき")
    flash(SHIRI + 1.3, "&HE0FFE0&"); dmg(470, 200, "-35", SHIRI + 1.3)
    T(360, 660, 90, "&H3030FF&", "PINCH", MAMO, STOP - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    # ---- §19 C2：一時停止の2択（答えは本編ですぐ）
    S(STOP, OJI1 - 0.05, rect(30, 520, 690, 840), "&H000000&", "&H28&", 16, pop)
    T(360, 570, 30, "&HC0C0C0&", "一時停止", STOP, OJI1 - 0.05, 17, "", 2)
    T(360, 630, 50, "&HFFFFFF&", "レイの次の一手は？", STOP, OJI1 - 0.05, 17, pop, 5)
    S(STOP + 0.15, OJI1 - 0.05, rect(70, 680, 650, 744), "&HB08030&", "&H10&", 17, r"\fad(120,0)")
    T(360, 712, 42, "&HFFFFFF&", "A　水をかける", STOP + 0.15, OJI1 - 0.05, 18, r"\fad(120,0)", 3, "&H303030&")
    S(STOP + 0.3, OJI1 - 0.05, rect(70, 756, 650, 820), "&H3030B0&", "&H10&", 17, r"\fad(120,0)")
    T(360, 788, 42, "&HFFFFFF&", "B　おじぎする", STOP + 0.3, OJI1 - 0.05, 18, r"\fad(120,0)", 3, "&H303030&")
    # ---- 反撃：深いおじぎ（接客技⑩）
    T(360, 700, 96, "&H30E0FF&", "COUNTER", OJI1, OJI1 + 0.8, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(OJI1, KO - 0.05, "接客技⑩", "深いおじぎ", "&HFFC060&")
    for k, s in enumerate(SPILL[:3]):
        flash(s); dmg(430, 130, "-33" if k < 2 else "-34", s, "&H30E0FF&")
        T(600, 260, 44, "&H30E0FF&", "%d HIT" % (k + 1), s, (SPILL[k + 1] if k < 2 else KO + 1.0), 17, pop + r"\i1", 5)
    NOTE(360, 1200, "※河童は、おじぎを返さずにいられない", SPILL[0] + 0.1, OJI2 + 0.9, 32)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※お皿が、からっぽになりました", KO + 0.3, MIZU - 0.05, 34)
    NOTE(360, 1200, "※また、こぼれました", SPILL[3] + 0.2, RECEIPT - 0.05, 36)
    # ---- レシート（絶対事項）
    R0, R1 = RECEIPT, TAG - 0.15
    S(R0, R1, rect(150, 70, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    y = 120
    for k, (txt, fs, col) in enumerate(RECEIPT_ROWS):
        t0 = R0 + 0.35 + 0.12 * k
        E(t0, R1, "count", r"{\an5\pos(360,%d)\fs%d\c%s\bord0\fad(80,200)}%s" % (y, fs, col, txt), 14)
        y += {36: 50, 22: 42, 26: 52, 42: 66, 28: 56}[fs]
    # ---- §19 F1＋F5：次の客の影（決め台詞のあと）
    S(NEXT, END, rect(40, 200, 680, 515), "&H000000&", "&H30&", 14, pop)
    T(360, 255, 44, "&HB0FFC0&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 330, 58, "&HFFFFFF&", "あの客が、また来る", NEXT + 0.2, END, 15, pop, 5)
    T(360, 405, 36, "&H30E0FF&", "ヒント：時速100km", NEXT + 0.6, END, 15, r"\fad(150,0)", 3)
    T(360, 470, 32, "&HFFFFFF&", "当てた人は、次の話で紹介します", NEXT + 0.9, END, 15, r"\fad(150,0)", 3)   # 絶対事項（毎話）
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        if who == "rei" and HOLD and st_ < HOLD_AT + 2.0: text = "（レイ）" + text   # 河童が映っている中のレイの声（字幕だけに名前。声には入れない）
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
def drip(f=1400):
    return sweep(f, f * 1.8, 0.06, 0.025) * 0.5
def splash(sec=0.6):
    tt = R.tt(sec); return mx(R.bp(R.noise(sec), 700, 5000) * np.exp(-tt / 0.15) * 0.8, R.lp(R.kick(120, 60, 0.15, 0.04), 900) * 0.3)
def pour(sec=1.1):
    tt = R.tt(sec); env = np.minimum(1, np.minimum(tt / 0.08, (sec - tt) / 0.15))
    return R.bp(R.noise(sec), 1200, 4500) * (0.6 + 0.4 * np.sin(2 * np.pi * 9 * tt)) * env * 0.35
def stomp(): return mx(R.lp(R.kick(80, 38, 0.4, 0.1), 600) * 1.3, R.lp(R.noise(0.3), 400) * R.dec(0.3, 0.08) * 0.5)
def scratch(sec=0.35):
    """一時停止：レコードが止まる音"""
    tt = R.tt(sec); f = 900 * (1 - tt / sec) + 60
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * 0.3 * (1 - tt / sec) + R.bp(R.noise(sec), 800, 3000) * 0.15 * (1 - tt / sec)
def footsteps_fast(add_, t0, t1):
    t = t0; k = 0
    while t < t1:
        add_(R.lp(R.kick(160, 90, 0.05, 0.015), 1500) * 0.5, t, 0.2, 0.15 * (-1) ** k); t += 0.09; k += 1
def bgm():
    beat = 60 / 112; t = 0.0; k = 0                                    # 冒頭：ぽたぽた歩くピチカート（ちょっと間の抜けた）
    while t < FIGHT - 0.1:
        add(B.chip(B.nf(["C4", "E4", "G4", "E4", "D4", "F4", "A4", "F4"][k % 8]), 0.12, 0.5), t, 0.035)
        if k % 2 == 0: add(B.chip(B.nf(["C3", "G2"][(k // 2) % 2]), 0.16, 0.5), t, 0.04)
        t += beat / 2; k += 1
    beat = 60 / 150; t = FIGHT; k = 0                                  # バトル：太鼓（すもう）＋電子音
    while t < STOP - 0.05:
        if k % 2 == 0: add(R.lp(R.kick(110, 55, 0.25, 0.07), 1000), t, 0.15)
        add(B.chip(B.nf(["A2", "A2", "C3", "D3"][(k // 2) % 4]), 0.14, 0.45), t, 0.045)
        t += beat; k += 1
    beat = 60 / 120; t = OJI1; k = 0                                   # おじぎ：ていねいな行進（鐘のような和音）
    while t < KO - 0.2:
        add(B.chip(B.nf(["E4", "G4", "C5", "G4"][k % 4]), 0.1, 0.3), t, 0.035)
        if k % 2 == 0: add(B.chip(B.nf(["C3", "G2"][(k // 2) % 2]), 0.14, 0.45), t, 0.045)
        t += beat; k += 1
    beat = 60 / 84; t = KO + 0.9; k = 0                                # K.O. のあと：ほっこりのオルゴール
    while t < TAG - 0.8:
        if k % 4 == 0: add(B.pad([B.nf(n) for n in (("F3", "A3", "C4"), ("C3", "E3", "G3"))[(k // 4) % 2]], beat * 4.2, 900), t, 0.06)
        add(B.music_box(B.nf(["C5", "E5", "G5", "E5", "F5", "A5", "G5", "E5"][k % 8]), 0.9), t, 0.03)
        t += beat; k += 1
    B.lofi_drums(add, RECEIPT, TAG - 0.8, 84, 0.6)

def build_sfx():
    bgm()
    add(K11.pinpon() * 0.6, 0.0, 0.35)                                 # 入店のチャイム
    for i in range(8): add(drip(1300 + 120 * (i % 3)), 0.3 + 0.45 * i, 0.12)   # ぽたぽた
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(stomp(), SUMO + 0.85, 0.5); add(stomp(), SUMO + 1.6, 0.5)      # しこ
    add(K.whoosh(0.25), HARI - 0.7, 0.3); add(K.hit(1.4), HARI - 0.5, 0.45); add(K.hit(1.0), HARI + 0.4, 0.3)
    add(K.whoosh(0.3), SHIRI + 1.1, 0.3); add(K.hit(1.2), SHIRI + 1.3, 0.4)
    add(scratch(), STOP, 0.5)
    add(K.whoosh(0.25), OJI1 + 0.2, 0.3)
    for k, s in enumerate(SPILL[:3]):
        add(K.whoosh(0.2, 300, 3000), s - 0.45, 0.2); add(splash(), s, 0.45); add(K.hit(1.0), s + 0.02, 0.25)
    add(bigthud(), KO, 0.4); add(K11.ko_bell(), KO, 0.3)
    add(pour(1.1), MIZU + 0.3, 0.45)
    add(K11.twinkle() if hasattr(K11, "twinkle") else tone(2637, 0.6, 0.2), MIZU + 1.2, 0.25)
    add(splash(), SPILL[3], 0.45)
    add(printer(0.8), RECEIPT + 0.3, 0.5); add(printer(0.6), RECEIPT + 1.2, 0.4)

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
    add(K11.pinpon() * 0.5, NEXT + 0.1, 0.3); footsteps_fast(add, NEXT + 0.1, END - 0.3)   # 予告：ものすごい速さの足音
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb25_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb25_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep25.mp4")
    src = os.path.join(HERE, "frames_KB25_post" if os.path.isdir(os.path.join(HERE, "frames_KB25_post")) else "frames_KB25", "%04d.png")
    # 一時停止（C2）：色を少しぬいて、止まった感じを出す
    st = "between(t,%.3f,%.3f)" % (STOP, OJI1 - 0.05)
    cuts = [0.0] + [a for a, _ in HOLDS]; n = len(cuts)
    hold = "[0:v]split=%d%s;" % (n, "".join("[h%d]" % i for i in range(n)))
    for i in range(n):
        tr = "trim=start=%.4f" % cuts[i] + (":end=%.4f" % cuts[i + 1] if i + 1 < n else "")
        pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % HOLDS[i][1] if i + 1 < n else ""
        hold += "[h%d]%s,setpts=PTS-STARTPTS%s[g%d];" % (i, tr, pad, i)
    hold += "".join("[g%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0[s];[s]" % n
    fc = hold + "tpad=stop_mode=clone:stop_duration=0.5[b];[b]hue=s=0.35:enable='%s'[d];[d]ass=kb25_ui.ass[v]" % st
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
