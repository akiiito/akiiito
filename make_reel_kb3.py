"""
make_reel_kb3.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第3話「床の客」
  1) --voice で声（kb3_voice.npy / kb3_lines.json）
  2) create_kb3.py → post_kb3.py --src frames_KB3 --dst frames_KB3_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep3.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB3 as LINES0
from kb3_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),       # レイ（深夜バイトの先輩）：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),       # 新人くん：あわてる
    "teke": (1717361477, 1717361474, -0.04, 0.95, 1.1),     # テケテケ（みちのくあいり 恐怖／怒り）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "teke": (0, 0, 1.25, 0.2)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("半額", "はんがく"), ("袋", "ぶくろ"), ("何者", "なにもの"), ("時給", "じきゅう"), ("お客様", "おきゃくさま"), ("足元", "あしもと"), ("天井", "てんじょう"), ("台車", "だいしゃ"), ("常連", "じょうれん")]
VOICE_NPY = os.path.join(HERE, "kb3_voice.npy"); LINES_JSON = os.path.join(HERE, "kb3_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: teke,{f},74,&H006060FF,&H006060FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---------------------------------------------------------------- HP（格ゲー）
def hp_teke(t):
    h = 100.0
    if t >= CRASH: h -= 35
    if t >= LAND: h -= 20
    if t >= PUNCH: h = max(0.0, 45 - 45 * (t - PUNCH) / 0.2)
    return h


def build_ui(path):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    big = r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)"
    T = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):     # マンガの擬音
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):                                   # 状況の説明（黄色い札）：一度にひとつだけ
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def ARROW(x, y, t0, t1, down=True, col="&H20E0FF&"):                  # 指さし矢印
        d = "m %d %d l %d %d l %d %d l %d %d l %d %d l %d %d l %d %d" % ((x - 18, y - 60, x + 18, y - 60, x + 18, y, x + 42, y, x, y + 50, x - 42, y, x - 18, y) if down else
                                                                         (x - 18, y + 60, x + 18, y + 60, x + 18, y, x + 42, y, x, y - 50, x - 42, y, x - 18, y))
        S(t0, t1, d, col, "&H00&", 15, r"\bord4\3c&H000000&\fad(60,120)\t(0,300,\fscy110)\t(300,600,\fscy100)")
    # ---- マニュアル（ルール3）
    S(0.0, LAP, rect(40, 110, 680, 330), "&HF4F8FA&", "&H10&", 11, r"\fad(0,150)")
    S(0.0, LAP, rect(40, 110, 680, 165), "&H2A7A1E&", "&H00&", 12, r"\fad(0,150)")
    T(360, 138, 34, "&HFFFFFF&", "深夜勤務マニュアル", 0.0, LAP, 13, r"\fad(0,150)", 0)
    T(360, 200, 40, "&H303030&", "ルール3", 0.05, LAP, 13, pop + r"\fad(0,150)", 0)
    T(360, 262, 31, "&H2020D0&", "床の客に、足の話をしてはいけない", 0.25, LAP, 13, pop + r"\fad(0,150)", 0)
    T(580, 345, 64, "&H2020F0&", "違反", VIOL, LAP, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    T(600, 425, 34, "&H60FF60&", "AM 3:03", 0.0, LAP, 13, r"\fad(0,150)", 3, "&H002000&")
    # ---- 登場：テケテケテケ（床をはう文字）
    for k in range(4):
        T(150 + 140 * k, 1010 - 20 * (k % 2), 58, "&HFFFFFF&", "テケ", TEKESND + 0.18 * k, REVEAL + 0.3, 17, r"\i1\frz-6\fad(80,120)", 5)
    NOTE(360, 1180, "足もとにいます", REVEAL + 0.1, ASHIMOTO + 0.9, 38)
    # ---- 一周
    SFXT(360, 560, 120, "&H4040FF&", "テケテケテケテケ", LAP0, 1.9, -4, "&H000060&")
    NOTE(360, 850, "※天井です", LAP0 + 0.75, LAP1, 40)
    T(560, 980, 34, "&HFFFFFF&", "※回転中", LAP0 + 0.3, LAP1 + 0.3, 16, pop, 4)
    SFXT(380, 760, 140, "&H2040FF&", "ドゴォ！", SORRY + 0.3, 0.8, 8, "&HFFFFFF&")
    T(560, 980, 34, "&HFFFFFF&", "※土下座です", SORRY + 0.5, VS, 16, pop, 4)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H2020B0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(500, 900, 58, "&HFFFFFF&", "異形　テケテケ", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H101040&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.45, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 84, "&HFFFFFF&", "ROUND 3", FIGHT, FIGHT + 0.55, 15, big + r"\i1", 7)
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT + 0.5, FIGHT + 1.0, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.4
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_teke(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "テケテケ", FIGHT, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    # ---- 技の名前（一度にひとつ）
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(160, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(560,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(DASH, WAX - 0.05, "異形の技", "時速150キロ", "&H8040FF&", True)
    move(WAX, SLIP + 0.3, "技①", "床ワックス", "&H30D0FF&")
    move(WALL, UE, "異形の技", "天井ダッシュ", "&H3030FF&", True)
    move(DAISHA, LAND + 0.4, "技②", "台車、おひとつ", "&H40C0FF&")
    move(UPPER, PUNCH + 0.3, "必殺", "発車オーライ", "&HFFFFFF&")
    # ---- 戦いの説明（何が起きたか）
    ARROW(360, 880, WAX + 0.2, SLIP, True); NOTE(360, 780, "床がツルツル", WAX + 0.2, SLIP, 40)
    SFXT(360, 640, 150, "&HFFF080&", "ツルーーッ", SLIP, 1.0, -12, "&H804000&")
    SFXT(360, 620, 150, "&H30D0FF&", "ドガシャーン！", CRASH, 0.9, 8, "&H0040A0&")
    NOTE(360, 860, "※レジに激突", CRASH + 0.25, SUBERU + 0.4, 40)
    ARROW(360, 420, CEIL1 - 0.3, DROP, False, "&H4040FF&"); NOTE(360, 560, "真上！", CEIL1 - 0.3, DROP, 48)
    NOTE(360, 980, "落ちる場所に、台車", DAISHA + 0.3, DROP, 38)
    SFXT(360, 700, 140, "&HFFFFFF&", "ストン", LAND, 0.8, 0)
    T(360, 860, 40, "&H101010&", "台車 ¥12,800", LAND + 0.4, IRANAI + 1.4, 16, pop, 0, "&H101010&")
    S(LAND + 0.4, IRANAI + 1.4, rect(200, 825, 520, 895), "&H40F0FF&", "&H00&", 15, pop)
    T(360, 930, 32, "&HFFFFFF&", "※足のかわり", LAND + 0.6, IRANAI + 1.4, 16, pop, 4)
    SFXT(300, 760, 120, "&HFF90FF&", "コロコロ♡", IRANAI, 1.2, 6, "&H600060&")
    SFXT(360, 640, 170, "&H30E0FF&", "ドゴォォン！！", PUNCH, 0.9, -6, "&H0000C0&")
    NOTE(360, 900, "自動ドアから、外へ", PUNCH + 0.3, STAR, 38)
    # ---- K.O. ／キラーン
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 760, 200, "&H2020F0&", "K.O.", KO + 0.05, PUNCH + 1.0, 17, big + r"\i1\fad(0,200)", 10, "&HFFFFFF&")
    S(STAR, STAR + 0.7, "m 360 568 l 372 628 l 430 640 l 372 652 l 360 712 l 348 652 l 290 640 l 348 628", "&HFFFFFF&", "&H00&", 17,
      r"\org(360,640)\fscx10\fscy10\t(0,150,\fscx100\fscy100\frz45)\t(450,700,\fscx10\fscy10)")
    SFXT(400, 820, 100, "&H40F0FF&", "キラーン☆", STAR + 0.05, 0.9, 10, "&H006060&")
    # ---- レシート
    R0 = REPAIR; R1 = RETURN
    S(R0, R1, rect(150, 110, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,450)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("ご来店ありがとうございます", 22, 205), ("3:13  レジ#2  担当 レイ", 22, 240),
            ("床用ワックス　×1　 ¥398", 28, 300), ("台車　　　　　×1　¥12,800", 28, 342), ("レジ　修理", 28, 384), ("　　　　　　¥880,000", 28, 422),
            ("――――――――――――", 24, 458), ("合計　¥893,198", 42, 505), ("お支払い　経費", 28, 560), ("ポイント　0pt", 22, 600)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,450)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    SFXT(360, 980, 130, "&HFFFFFF&", "キキーッ！", STOP - 0.1, 0.9, 4)
    T(540, 1150, 36, "&HFFFFFF&", "※また来た", STOP + 0.2, BACK, 16, pop, 4)
    # ---- 次の客
    T(360, 300, 40, "&HFFFFFF&", "AM 3:33", CHIME, ENDCARD, 13, pop, 4, "&H000000&")
    NOTE(360, 420, "ドアに、頭がつかえてる", CHIME + 0.5, ENDCARD, 34)
    # ---- エンドカード
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H60&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,175)\fs40\c&HFFFFFF&\3c&H000000&\bord4\fad(300,0)}深夜2時のコンビニ\N{\fs32\c&H60FF60&}―異形接客マニュアル―", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,300)\fs58\c&HFFFFFF&\3c&H000000&\bord5%s\fad(200,0)}次に来る客、決めて" % pop, 16)
    for k, (txt, col) in enumerate((("A　口裂け女", "&H3030B0&"), ("B　のっぺらぼう", "&HB07040&"), ("C　八尺様", "&H309060&"))):
        y0_ = 420 + k * 150
        S(ENDCARD + 1.0 + 0.2 * k, END, rect(30, y0_, 690, y0_ + 120), col, "&H00&", 16, r"\fad(150,0)")
        E(ENDCARD + 1.0 + 0.2 * k, END, "count", r"{\an4\pos(150,%d)\fs48\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}%s" % (y0_ + 60, txt), 17)
    E(ENDCARD + 1.8, END, "count", r"{\an5\pos(360,920)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで一番多い客が来店", 17)
    E(ENDCARD + 2.3, END, "count", r"{\an5\pos(360,1010)\fs32\c&HDDDDDD&\3c&H000000&\bord3\fad(200,0)}次回　ルール4", 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [ENDCARD])
        if who == "rei" and any(w in text for w in ("ワックス", "発車")): continue   # 技の名前は大きく出す
        if st_ < ENDCARD: E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- 効果音
def mx(*a):
    out = np.zeros(max(len(x) for x in a))
    for x in a: out[:len(x)] += x
    return out
def tone(f, sec, tau=None):
    tt = R.tt(sec); return np.sin(2 * np.pi * f * tt) * (np.exp(-tt / tau) if tau else np.minimum(1, (sec - tt) / 0.02))
def sweep(f0, f1, sec, amp_tau=None):
    tt = R.tt(sec); f = f0 * (f1 / f0) ** (tt / sec); y = np.sin(2 * np.pi * np.cumsum(f) / SR)
    return y * (np.exp(-tt / amp_tau) if amp_tau else np.minimum(1, np.minimum(tt / 0.02, (sec - tt) / 0.05)))
def hum(sec):
    tt = R.tt(sec); return (np.sin(2 * np.pi * 120 * tt) * 0.6 + 0.3 * np.sin(2 * np.pi * 240 * tt) + 0.1 * R.hp(R.noise(sec), 3000)) * 0.5
def tap(f=900):
    """テケ（手のひらで床をたたく音）"""
    return mx(R.lp(R.noise(0.05), 2500) * R.dec(0.05, 0.008) * 0.8, 0.6 * tone(f, 0.06, 0.012))
def teke(t0, sec, rate=12.0, gain=0.5, pan=0.0):
    k = 0
    while k / rate < sec:
        add(tap(820 if k % 2 else 1000), t0 + k / rate, gain, pan); k += 1
def wind(sec):
    n = R.noise(sec); tt = R.tt(sec); return R.bp(n, 300, 2500) * (0.6 + 0.4 * np.sin(2 * np.pi * 3.0 * tt)) * np.minimum(1, np.minimum(tt / 0.2, (sec - tt) / 0.3))
def squeak(sec=0.9): return sweep(1800, 2600, sec) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 9 * R.tt(sec)))) * 0.4
def splash(): return R.bp(R.noise(0.6), 500, 5000) * R.dec(0.6, 0.18) * 0.8
def rattle(sec): return R.bp(R.noise(sec), 1500, 6000) * (0.5 + 0.5 * np.abs(np.sin(2 * np.pi * 22 * R.tt(sec)))) * 0.5
def rocket(sec=1.2): return mx(0.5 * sweep(200, 1600, sec), R.bp(R.noise(sec), 800, 6000) * np.linspace(1, 0.2, R.n_(sec)) * 0.6)
def whistle_down(sec=0.6): return sweep(2400, 500, sec) * 0.5
def twinkle():
    out = np.zeros(R.n_(1.2))
    for k, f in enumerate([2093, 2637, 3136, 4186]):
        c = tone(f, 0.6, 0.18); o = R.n_(0.07 * k); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.6
def scratch(): return R.bp(R.noise(0.35), 400, 3000) * np.abs(np.sin(2 * np.pi * 6 * R.tt(0.35))) * 0.9
def door_chime():
    return tone(1319, 0.5, 0.25) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell():
    return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))

def bgm():
    add(hum(VS), 0.0, 0.04)
    add(B.pad([B.nf("C3"), B.nf("C#3"), B.nf("G3")], LAP - TEKESND, 600), TEKESND, 0.14)
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 160; t = FIGHT; k = 0
    lead = ["E5", "G5", "B5", "E5", "D5", "B4", "A4", "B4", "C5", "B4", "A4", "G4", "F#4", "G4", "A4", "B4"]
    prog = [("E2", ("E3", "G3", "B3")), ("C2", ("C3", "E3", "G3")), ("D2", ("D3", "F#3", "A3")), ("B1", ("B2", "D#3", "F#3"))]
    while t < KO - 0.05:
        if LAND <= t < UPPER: t += beat; k += 1; continue
        lo, ch = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    t = LAND + 0.4                                                      # 台車でくるくる：オルゴール
    for n in ["E5", "G5", "C6", "B5", "G5", "E5", "D5", "G5", "C6", "E6", "D6", "C6"]:
        add(B.chip(B.nf(n), 0.35, 0.2), t, 0.05); t += 0.25
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), STAR + j * 0.16, 0.08)
    beat = 60 / 84; t = REPAIR; k = 0
    prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    while t < END - 0.3:
        lo, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, REPAIR, CHIME, 84, 0.7)

def build_sfx():
    bgm()
    a, b = door_chime(); add(a, 0.0, 0.45); add(b, 0.32, 0.45)
    teke(TEKESND, REVEAL - TEKESND, 12, 0.5); add(X.tinnitus(1.6, 5400), REVEAL, 0.04)
    add(G6.buzzer(0.5), VIOL, 0.35); add(K.hit(1.2), VIOL, 0.5)
    add(G6.roar(1.0, 120.0, 2), LAP, 0.4)
    teke(LAP0, LAP1 - LAP0, 22, 0.55, 0.0); add(wind(LAP1 - LAP0 + 0.4), LAP0, 0.6)
    for k in range(8): add(K.whoosh(0.2), LAP0 + k * 0.25, 0.3, 0.7 * math.sin(k * 1.3))
    add(K.whoosh(0.2), SORRY + 0.1, 0.5); add(K.hit(1.8), SORRY + 0.3, 0.9); add(K.crumble(0.6, 10), SORRY + 0.35, 0.5)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.45, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.5, 0.9)
    teke(RUN0, SLIP - RUN0, 20, 0.6)
    add(splash(), WAX + 0.1, 0.7); add(G6.sparkle(1.2), WAX + 0.4, 0.4)
    add(squeak(1.0), SLIP, 0.7); add(wind(1.0), SLIP, 0.5)
    add(K.boom_big(2.0), CRASH, 0.9); add(K.crumble(1.4, 40), CRASH, 0.8)
    for k in range(8): add(G6.wood(0.4), CRASH + 0.05 + k * 0.06, 0.4, 0.5 * (-1) ** k)
    add(G6.roar(0.8, 120.0, 2), SUBERU, 0.35)
    teke(WALL, CEIL1 - WALL, 20, 0.6); add(wind(CEIL1 - WALL), WALL, 0.4)
    add(rattle(0.5), DAISHA + 0.1, 0.6); add(whistle_down(DROP - LAND + 0.4), DROP, 0.5)
    add(K.hit(1.4), LAND, 0.8); add(scratch(), LAND + 0.05, 0.5); add(G6.sparkle(1.4), LAND + 0.4, 0.4)
    add(rattle(IRANAI + 1.8 - LAND - 0.6), LAND + 0.6, 0.35); add(G6.heart(), IRANAI, 0.6)
    add(sweep(60, 200, PUNCH - UPPER) * 0.5, UPPER + 0.1, 0.4)
    add(K.boom_big(2.4), PUNCH, 1.0); add(K.hit(2.4), PUNCH, 0.9); add(rocket(1.4), PUNCH + 0.05, 0.7); add(rattle(1.4), PUNCH + 0.05, 0.6)
    add(ko_bell(), KO, 0.5); add(twinkle(), STAR, 0.7)
    add(rocket(0.8), RETURN, 0.5); add(rattle(STOP - RETURN), RETURN, 0.6); add(squeak(0.6), STOP - 0.2, 0.7); add(K.hit(1.0), STOP, 0.5)
    a, b = door_chime(); add(a, CHIME, 0.55); add(b, CHIME + 0.32, 0.55); add(X.braam(2.4, 28.0), CHIME + 0.6, 0.45)
    add(K.hit(1.2), ENDCARD, 0.5)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(1.2):] *= np.linspace(1, 0, R.n_(1.2))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb3_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb3_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep3.mp4")
    em = []
    for nm, ch in (("a", "😷"), ("b", "😶"), ("c", "👒"), ("down", "👇")):
        pth = os.path.join(HERE, "kb3_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = ENDCARD + 1.0
    fc = ("[0:v]vignette=PI/6,ass=kb3_ui.ass[v0];"
          "[2:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];[5:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e4];"
          "[v0][e1]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v3];[v3][e4]overlay=x=870:y=1665:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.2, T0 + 0.4, T0 + 0.8, 3 * (420 + 60) // 2 - 50, T0, 3 * (570 + 60) // 2 - 50, T0 + 0.2, 3 * (720 + 60) // 2 - 50, T0 + 0.4, T0 + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_KB3_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2], "-loop", "1", "-i", em[3],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow", "-maxrate", "9M", "-bufsize", "18M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "teke"]
        _add = R.add
        def add_fx(sig, t, gain=1.0, pan=0.0):
            if any(abs(t - m) < 0.6 for m in mon_t): sig = G6.mon_fx(sig)
            return _add(sig, t, gain, pan)
        R.add = add_fx
        R.build_voice()
        R.add = _add
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON); return
    render_mp4()

if __name__ == "__main__":
    main()
