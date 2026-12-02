"""
make_reel_kb1.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第1話「首の長いお客様」
  1) --voice で声（kb1_voice.npy / kb1_lines.json）
  2) create_kb1.py → post_kb1.py --src frames_KB1 --dst frames_KB1_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep1.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB1 as LINES0
from kb1_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 0.95, 0.7),       # レイ（深夜バイトの先輩）：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.1, 1.3),       # 新人くん：あわてる
    "roku": (1717361472, 1717361472, -0.1, 0.85, 0.7),     # ろくろ首（女の声が低く歪む）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "roku": (0, 0, 1.3, 0.3)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("半額", "はんがく"), ("袋", "ぶくろ"), ("何者", "なにもの"), ("時給", "じきゅう"), ("お客様", "おきゃくさま")]
VOICE_NPY = os.path.join(HERE, "kb1_voice.npy"); LINES_JSON = os.path.join(HERE, "kb1_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: roku,{f},74,&H00F040C0,&H00F040C0,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---------------------------------------------------------------- HP（格ゲー）
def hp_roku(t):
    if t < SEAL + 0.15: return 100.0
    if t < TONG: return 100 - 50 * min(1.0, (t - SEAL - 0.15) / 0.5)
    hits = [TONG + 0.35 + 0.16 * k for k in range(12)]
    if t < BAG + 0.6: return 50 - 38 * sum(1 for h in hits if t >= h) / 12
    return max(0.0, 12 - 12 * (t - BAG - 0.6) / 0.6)
def hp_rei(t):
    if t < COIL + 0.4: return 100.0
    if t < TONG: return 100 - 62 * min(1.0, (t - COIL - 0.4) / 1.0)
    return 38.0
HITS_TONG = [TONG + 0.35 + 0.16 * k for k in range(12)]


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
    # ---- 0〜：マニュアルのカード（ルール1）
    S(0.0, LUNGE, rect(40, 110, 680, 330), "&HF4F8FA&", "&H10&", 11, r"\fad(0,150)")
    S(0.0, LUNGE, rect(40, 110, 680, 165), "&H2A7A1E&", "&H00&", 12, r"\fad(0,150)")
    T(360, 138, 34, "&HFFFFFF&", "深夜勤務マニュアル", 0.0, LUNGE, 13, r"\fad(0,150)", 0)
    T(360, 205, 40, "&H303030&", "ルール1", 0.05, LUNGE, 13, pop + r"\fad(0,150)", 0)
    T(360, 270, 46, "&H2020D0&", "客の顔を、見上げてはいけない", 0.25, LUNGE, 13, pop + r"\fad(0,150)", 0)
    T(560, 245, 64, "&H2020F0&", "違反", MITANE, LUNGE, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    # ---- 冒頭の上に「深夜2:22」
    T(600, 380, 34, "&H60FF60&", "AM 2:22", 0.0, LUNGE, 13, r"\fad(0,150)", 3, "&H002000&")
    # ---- VS 画面
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H5020A0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(500, 900, 58, "&HFFFFFF&", "異形　ろくろ首", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H401040&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.45, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    # ---- ROUND 1 / FIGHT
    T(360, 560, 84, "&HFFFFFF&", "ROUND 1", FIGHT, FIGHT + 0.55, 15, big + r"\i1", 7)
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT + 0.5, FIGHT + 1.1, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP バー（FIGHT 〜 K.O.）
    t = FIGHT; step = 1 / 24
    while t < RECEIPT:
        t1 = t + step
        hr, hk = hp_rei(t), hp_roku(t)
        x0, x1, y0, y1 = 24, 340, 70, 102
        S(t, t1, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(x1 - (x1 - x0) * hr / 100, y0, x1, y1), "&H30E070&" if hr > 40 else "&H3030F0&", "&H00&", 12)
        x0, x1 = 380, 696
        S(t, t1, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(x0, y0, x0 + (x1 - x0) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, RECEIPT, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "ろくろ首", FIGHT, RECEIPT, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    # ---- 技の名前（左からすべりこむ）
    def move(t0, t1, small, name, col):
        S(t0, t1, para(0, 300, 560, 410, 30), "&H000000&", "&H40&", 12, r"\move(-560,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs62\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    move(SCAN, SCAN + 1.8, "技①", "スキャン", "&H3030FF&")
    move(SEAL - 0.1, SEAL + 1.4, "技②", "半額シール", "&H20D8FF&")
    move(TONG, TONG + 2.4, "技③", "トング連撃", "&HFFC040&")
    move(BAG, BAG + 1.4, "必殺", "レジ袋・封印", "&HFFFFFF&")
    # ---- 値札（スキャン → 半額）
    def tag(t0, t1, half):
        S(t0, t1, rect(400, 470, 690, 690), "&H40F0FF&", "&H00&", 13, r"\fad(80,150)" + (pop if not half else ""))
        S(t0, t1, rect(400, 470, 690, 515), "&H1010C0&", "&H00&", 14, r"\fad(80,150)")
        T(545, 492, 30, "&HFFFFFF&", "異形・ろくろ首", t0, t1, 15, r"\fad(80,150)", 0)
        T(545, 565, 64, "&H101010&", "¥2,980", t0, t1, 15, r"\fad(80,150)", 0)
        T(545, 640, 28, "&H1010A0&", "弱点：首の付け根", t0, t1, 15, r"\fad(80,150)", 0)
        if half:
            S(t0 + 0.25, t1, "m 450 575 l 640 548 l 642 560 l 452 587", "&H1010E0&", "&H00&", 16, r"\fad(0,150)")
            S(t0 + 0.2, t1, "m 545 440 b 610 440 650 480 650 520 b 650 560 610 600 545 600 b 480 600 440 560 440 520 b 440 480 480 440 545 440", "&H1010E0&", "&H00&", 16, big + r"\fad(0,150)")
            T(545, 495, 34, "&HFFFFFF&", "半額", t0 + 0.2, t1, 17, big + r"\fad(0,150)", 0)
            T(545, 545, 40, "&HFFFFFF&", "¥1,490", t0 + 0.2, t1, 17, big + r"\fad(0,150)", 0)
    tag(SCAN + 0.6, WHIP - 0.1, False)
    tag(SEAL + 0.1, YASUKU + 0.6, True)
    T(360, 760, 110, "&H20E0FF&", "50%OFF", SEAL + 0.2, SEAL + 1.3, 16, big + r"\frz8\fad(0,150)", 8, "&H1010C0&")
    T(360, 860, 40, "&HFFFFFF&", "HPも、きっかり半分", SEAL + 0.5, SEAL + 1.6, 16, pop + r"\fad(0,150)", 5)
    # ---- 巻きつき：ピンチ
    S(COIL + 0.4, TONG, rect(0, 0, 720, 1280), "&H0000C0&", "&HB0&", 10, r"\fad(150,150)")
    T(140, 175, 40, "&H3030FF&", "DANGER", COIL + 0.5, TONG, 14, r"\t(0,300,\alpha&H80&)\t(300,600,\alpha&H00&)", 4, "&HFFFFFF&")
    # ---- コンボ
    for k, h in enumerate(HITS_TONG):
        t1 = HITS_TONG[k + 1] if k + 1 < len(HITS_TONG) else h + 1.0
        E(h, t1, "count", r"{\an6\pos(690,560)\fs%d\c&H30E0FF&\3c&H000000&\bord6\i1%s}%d{\fs40}HIT" % (100 if k < 11 else 130, big, k + 1), 15)
    # ---- K.O.
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    T(360, 600, 200, "&H2020F0&", "K.O.", KO + 0.05, RECEIPT - 0.1, 17, big + r"\i1\fad(0,200)", 10, "&HFFFFFF&")
    T(360, 760, 44, "&HFFFFFF&", "お買い上げ、ありがとうございました", KO + 0.5, RECEIPT - 0.1, 17, pop + r"\fad(0,200)", 5)
    # ---- レシート
    R0 = RECEIPT; R1 = POINT + 2.0
    S(R0, R1, rect(170, 120, 550, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,450)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 170), ("ご来店ありがとうございます", 22, 215), ("2:24  レジ#2  担当 レイ", 22, 250),
            ("異形 ろくろ首　×1　¥2,980", 28, 320), ("　半額シール　　−¥1,490", 28, 365), ("――――――――――――", 24, 400),
            ("合計　　¥1,490", 44, 450), ("お預かり　レジ袋（大）", 24, 510), ("ポイント　14pt", 24, 550)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,450)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    # ---- 次の客
    T(360, 300, 40, "&HFFFFFF&", "AM 2:44", CHIME, ENDCARD, 13, pop, 4, "&H000000&")
    # ---- エンドカード：次の客をコメントで決める
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H60&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,175)\fs40\c&HFFFFFF&\3c&H000000&\bord4\fad(300,0)}深夜2時のコンビニ\N{\fs32\c&H60FF60&}―異形接客マニュアル―", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,300)\fs58\c&HFFFFFF&\3c&H000000&\bord5%s\fad(200,0)}次に来る客、決めて" % pop, 16)
    for k, (txt, col) in enumerate((("A　口裂け女", "&H3040C0&"), ("B　のっぺらぼう", "&HB07040&"), ("C　人面犬", "&H309060&"))):
        y0 = 420 + k * 150
        S(ENDCARD + 1.0 + 0.2 * k, END, rect(30, y0, 690, y0 + 120), col, "&H00&", 16, r"\fad(150,0)")
        E(ENDCARD + 1.0 + 0.2 * k, END, "count", r"{\an4\pos(150,%d)\fs48\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}%s" % (y0 + 60, txt), 17)
    E(ENDCARD + 1.8, END, "count", r"{\an5\pos(360,920)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで一番多い客が来店", 17)
    E(ENDCARD + 2.3, END, "count", r"{\an5\pos(360,1010)\fs32\c&HDDDDDD&\3c&H000000&\bord3\fad(200,0)}次回　ルール2", 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [ENDCARD])
        if who == "rei" and any(w in text for w in ("スキャン", "半額", "トング")): continue   # 技の名前は大きく出すので字幕は出さない
        if st_ < ENDCARD: E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")


# ---------------------------------------------------------------- 効果音
def tone(f, sec, tau=None):
    tt = R.tt(sec); return np.sin(2 * np.pi * f * tt) * (np.exp(-tt / tau) if tau else np.minimum(1, (sec - tt) / 0.02))
def scan_beep(): return tone(2400, 0.12) * 0.8 + 0.3 * tone(4800, 0.12)
def hum(sec):
    tt = R.tt(sec); return (np.sin(2 * np.pi * 120 * tt) * 0.6 + 0.3 * np.sin(2 * np.pi * 240 * tt) + 0.1 * R.hp(R.noise(sec), 3000)) * 0.5
def flicker(sec=0.5, seed=1):
    rg = np.random.default_rng(seed); out = np.zeros(R.n_(sec))
    for k in range(6):
        o = int(rg.uniform(0, sec - 0.03) * SR); c = R.bp(R.noise(0.03), 1500, 8000) * R.dec(0.03, 0.006); out[o:o + len(c)] += c
    return out
def stretch(sec=0.8):
    """首がのびる：ぎちぎち＋ゴムがのびる音"""
    tt = R.tt(sec); f = 180 + 500 * tt / sec
    return 0.5 * np.sin(2 * np.pi * np.cumsum(f) / SR) * np.minimum(1, tt / 0.05) * np.exp(-tt / sec) + 0.5 * G6.flesh(sec, 3)
def mx(*a):
    out = np.zeros(max(len(x) for x in a))
    for x in a: out[:len(x)] += x
    return out
def slap():
    a = R.lp(R.noise(0.12), 3000) * R.dec(0.12, 0.02) * 1.2; b = 0.5 * R.kick(220, 90, 0.15, 0.04)
    out = np.zeros(max(len(a), len(b))); out[:len(a)] += a; out[:len(b)] += b; return out
def tong_click():
    return mx(R.bp(R.noise(0.04), 2500, 9000) * R.dec(0.04, 0.008), 0.4 * tone(3100, 0.05, 0.01))
def crinkle(sec=1.2, seed=2):
    rg = np.random.default_rng(seed); out = np.zeros(R.n_(sec))
    for k in range(int(sec * 70)):
        o = int(rg.uniform(0, sec - 0.02) * SR); c = R.bp(R.noise(0.02), 2000, 10000) * R.dec(0.02, 0.004) * rg.uniform(0.3, 1.0); out[o:o + len(c)] += c
    return out * 0.6
def printer(sec=1.2):
    out = np.zeros(R.n_(sec))
    for k in range(int(sec / 0.03)):
        o = int(k * 0.03 * SR); c = R.bp(R.noise(0.02), 800, 5000) * R.dec(0.02, 0.006); out[o:o + len(c)] += c
    return out * 0.5
def door_chime():
    return np.concatenate([tone(1319, 0.5, 0.25), np.zeros(0)]) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell():
    return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))

def bgm():
    # ① 店内（0〜VS）：ゆるいローファイ＋蛍光灯のうなり（見上げたら音が濁る）
    beat = 60 / 84; prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    t = 0.0; k = 0
    while t < LOOKUP:
        lo, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.1)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.05)
        t += beat; k += 1
    B.lofi_drums(add, 0.0, LOOKUP, 84, 0.8)
    add(hum(VS), 0.0, 0.05)
    add(B.pad([B.nf("C3"), B.nf("C#3"), B.nf("G3")], IRASSHAI - LOOKUP + 0.5, 600), LOOKUP, 0.14)   # 不協和
    # ② VS → 戦い（FIGHT〜KO）：速いピコピコ（160）
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 160; t = FIGHT; k = 0
    lead = ["A4", "C5", "E5", "A5", "G5", "E5", "D5", "E5", "F5", "E5", "D5", "C5", "B4", "C5", "D5", "E5"]
    prog = [("A2", ("A3", "C4", "E4")), ("F2", ("F3", "A3", "C4")), ("G2", ("G3", "B3", "D4")), ("E2", ("E3", "G#3", "B3"))]
    while t < KO - 0.05:
        lo, ch = prog[(k // 8) % 4]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo), 0.18, 0.5), t, 0.08)
        if not (COIL < t < TONG): add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        else: add(B.chip(B.nf(ch[k % 3]) / 2, 0.2, 0.5), t, 0.05)
        t += beat; k += 1
    # ③ 勝ち（KO〜）：ファンファーレ → また店内
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + 0.6 + j * 0.16, 0.08)
    beat = 60 / 84; t = RECEIPT; k = 0
    while t < END - 0.3:
        lo, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, RECEIPT, CHIME, 84, 0.7)

def build_sfx():
    bgm()
    # 0秒：自動ドアとピンポン（フック）
    a, b = door_chime(); add(a, 0.0, 0.5); add(b, 0.32, 0.5)
    add(K.hit(1.0), 0.05, 0.35)
    # 見上げる：蛍光灯がちらつく
    add(X.braam(2.4, 30.0), LOOKUP + 0.3, 0.55); add(flicker(0.6, 1), LOOKUP + 0.2, 0.5); add(X.tinnitus(1.6, 5400), LOOKUP + 0.4, 0.05)
    add(G6.glitch_snd(0.4, 3), MITANE, 0.35); add(K.hit(1.2), MITANE + 0.9, 0.6); add(flicker(0.5, 4), MITANE + 0.5, 0.5)
    # 首が突っこむ → お盆で受ける
    add(stretch(0.6), LUNGE - 0.4, 0.6); add(K.whoosh(0.25), LUNGE - 0.15, 0.6); add(K.hit(1.4), GUARD, 0.8); add(G6.beep(660, 0.3), GUARD, 0.3)
    # いらっしゃいませ → VS
    add(K.hit(1.6), VS, 0.8); add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.8), VS + 0.45, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.5, 0.9)
    # スキャン：ピッ
    add(K.whoosh(0.2), SCAN + 0.05, 0.4); add(scan_beep(), SCAN + 0.45, 0.6); add(G6.notif(), SCAN + 0.6, 0.35)
    # なぎ払い → 商品が飛ぶ
    add(stretch(0.7), WHIP - 0.5, 0.5); add(X.whip(0.45), WHIP - 0.1, 0.6); add(K.hit(1.4), WHIP + 0.15, 0.7)
    for k in range(6): add(G6.wood(0.4), WHIP + 0.2 + k * 0.08, 0.3, 0.4 * (-1) ** k)
    add(K.whoosh(0.3), WHIP + 0.4, 0.5)
    # 半額シール
    add(K.whoosh(0.2), SEAL - 0.2, 0.5); add(slap(), SEAL + 0.12, 0.9); add(K.hit(1.6), SEAL + 0.14, 0.7); add(G6.sparkle(1.2), SEAL + 0.2, 0.3)
    add(G6.buzzer(0.5), SEAL + 0.25, 0.2)
    # 巻きつく
    add(stretch(1.0), COIL - 0.3, 0.6); add(G6.flesh(0.8, 7), COIL + 0.3, 0.5); add(G6.heart(), COIL + 0.8, 0.5); add(G6.heart(), COIL + 1.6, 0.55)
    # トング連撃
    add(K.whoosh(0.2), TONG + 0.1, 0.5)
    for k, h in enumerate(HITS_TONG):
        add(tong_click(), h - 0.03, 0.5, 0.3 * (-1) ** k); add(K.hit(0.9 + 0.05 * k), h, 0.45 + 0.02 * k, 0.2 * (-1) ** k)
    add(K.hit(2.0), HITS_TONG[-1], 0.8)
    # 突進 → レジ袋で封印 → K.O.
    add(G6.roar(1.6, 80.0, 2), RUSH, 0.7); add(stretch(0.8), RUSH, 0.4)
    add(crinkle(1.4, 5), BAG + 0.1, 0.8); add(K.whoosh(0.35), BAG + 0.4, 0.6); add(K.hit(1.6), BAG + 0.9, 0.7); add(crinkle(0.6, 6), BAG + 1.0, 0.7)
    add(K.boom_big(2.2), KO, 0.8); add(ko_bell(), KO + 0.05, 0.5)
    # レシート・ポイントカード
    add(printer(1.0), RECEIPT, 0.6); add(scan_beep(), RECEIPT + 1.0, 0.4)
    add(crinkle(0.5, 9), POINT + 2.0, 0.6)
    # 次の客：ピンポン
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
    wav = os.path.join(HERE, "kb1_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb1_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep1.mp4")
    em = []
    for nm, ch in (("a", "😷"), ("b", "😶"), ("c", "🐶"), ("down", "👇")):
        pth = os.path.join(HERE, "kb1_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = ENDCARD + 1.0
    fc = ("[0:v]vignette=PI/6,ass=kb1_ui.ass[v0];"
          "[2:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];[5:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e4];"
          "[v0][e1]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=900:y=%d:enable='gte(t,%.2f)'[v3];[v3][e4]overlay=x=870:y=1665:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.2, T0 + 0.4, T0 + 0.8, 3 * (420 + 60) // 2 - 50, T0, 3 * (570 + 60) // 2 - 50, T0 + 0.2, 3 * (720 + 60) // 2 - 50, T0 + 0.4, T0 + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_KB1_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2], "-loop", "1", "-i", em[3],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "20", "-preset", "slow", "-maxrate", "9M", "-bufsize", "18M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "roku"]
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
