"""
make_reel_kb12.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第12話 来店編「四天王最強」（鬼）　※作り直し版
  1) --voice で声（kb12_voice.npy / kb12_lines.json）
  2) create_kb12.py → post_kb6.py --src frames_KB12 --dst frames_KB12_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep12.mp4（--ui なら音と字幕だけ）
  冒頭3秒が勝負：0秒目から大見出し「四天王最強の鬼 vs 深夜バイト」と「ドン！！」、0.7秒でレイの声
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11                     # 効果音の部品（bigthud・ko_bell など）を借りる
from kb_lines import KB12 as LINES0
from kb12_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "oni": (1368642337, 1368642337, -0.12, 0.9, 1.1),       # 鬼（M2 怒り）：ひくく、ぶっきらぼう
    "boss": (1310138979, 1310138979, -0.08, 0.85, 1.0),     # 首領（阿井田 茂 Heavy）：ひくく、おもい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "oni": (0, 0, 1.25, 0.12), "boss": (0, 0, 1.2, 0.35)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("四天王", "してんのう"), ("最強", "さいきょう"), ("先輩", "せんぱい"), ("金棒", "かなぼう"),
             ("店内", "てんない"), ("節分", "せつぶん"), ("返シテ", "かえして"), ("素手", "すで"), ("壊ス", "こわす"), ("ルールハ", "ルールは"), ("首領ハ", "しゅりょうは"), ("在庫", "ざいこ"), ("首領", "しゅりょう"), ("行ク", "いく")]
VOICE_NPY = os.path.join(HERE, "kb12_voice.npy"); LINES_JSON = os.path.join(HERE, "kb12_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: oni,{f},80,&H0040C0FF,&H0040C0FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: boss,{f},76,&H004848FF,&H004848FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_rei(t):
    h = 100.0
    if t >= SMASH2: h = 100 - 55 * min(1.0, (t - SMASH2) / 0.5)                  # 2回目の一撃
    if t >= NURUI + 0.3: h = 45 - 44 * min(1.0, (t - NURUI - 0.3) / 0.6)           # 咆哮 → のこり1
    return h
def hp_oni(t):
    h = 100.0
    if t >= FINISH + 0.3: h = max(0.0, 100 - 100 * (t - FINISH - 0.3) / (KO - FINISH - 0.3))
    return h

def build_ui(path, after=-1.0):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0 and t0 >= after - 1e-6: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    big = r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)"
    T = lambda x, y, fs, col, txt, t0, t1, layer=13, ex="", bord=5, oc="&H000000&": E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), layer)
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def STAMPED(x, t0, t1):
        E(t0, t1, "count", r"{\an5\pos(%d,723)\fs66\c&H2828E6&\bord3\3c&HFFFFFF&\frz15\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,200)}撃破" % x, 16)
        E(t0, t1, "shape", r"{\an7\pos(%d,723)\p1\1c&H2828E6&\1a&H00&\bord0\shad0\fscx300\fscy300\t(0,120,\fscx125\fscy125)\fad(0,200)}" % x +
          "m 0 -62 b 34 -62 62 -34 62 0 b 62 34 34 62 0 62 b -34 62 -62 34 -62 0 b -62 -34 -34 -62 0 -62 m 0 -54 b -30 -54 -54 -30 -54 0 b -54 30 -30 54 0 54 b 30 54 54 30 54 0 b 54 -30 30 -54 0 -54{\\p0}", 16)
    # ---- 冒頭の大見出し（0秒目から：フェードなし）
    H1 = ORG1 - 0.05
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 70, "&H30D0FF&", "四天王最強の鬼", 0.0, H1, 11, "", 6, "&H000060&")
    T(360, 200, 56, "&HFFFFFF&", "vs　深夜バイト", 0.0, H1, 11, "", 5)
    SFXT(300, 640, 220, "&H30E0FF&", "ドゴォン！！", SLAM, 1.0, -8, "&H0000A0&")
    NOTE(360, 1200, "※カウンター、真っ二つ", SLAM + 0.5, ORG1 - 0.05, 40)
    # ---- 組織図（kb12_org.png を重ねる）：のこるは、鬼
    S(ORG1 + 0.3, ONI1 - 0.1, "m 16 626 l 184 626 l 184 868 l 16 868 l 16 626 m 26 636 l 26 858 l 174 858 l 174 636", "&H2020FF&", "&H00&", 16, r"\t(0,300,\1a&H60&)\t(300,600,\1a&H00&)\t(600,900,\1a&H60&)\t(900,1200,\1a&H00&)\t(1200,1500,\1a&H60&)")
    T(100, 600, 36, "&H3030FF&", "最強", ORG1 + 0.3, ONI1 - 0.1, 17, pop, 4, "&HFFFFFF&")
    NOTE(360, 1060, "※のこる四天王、最強の1人", ORG1 + 0.5, ONI1 - 0.1, 38)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H2020B0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.1, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(470, 900, 58, "&HFFFFFF&", "四天王最強　鬼", VS + 0.2, FIGHT, 14, r"\fad(100,0)", 6, "&H101060&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.25, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.5, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.0
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hr = hp_rei(t); hk = hp_oni(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        blinkred = hr < 30 and int(t * 6) % 2 == 0
        S(t, t1, para(340 - (340 - 24) * max(hr, 1.5) / 100, y0, 340, y1), ("&H3030F0&" if not blinkred else "&H8080FF&") if hr < 30 else "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(570, 130, 30, "&HFFFFFF&", "鬼", FIGHT, END_HP, 13, "", 3)
    T(360, 88, 40, "&H30E0FF&", "99", FIGHT, KO, 13, "", 4)
    T(250, 170, 56, "&H3030FF&", "のこり1！", PINCH, FINISH, 14, r"\fscx200\fscy200\t(0,120,\fscx100\fscy100)\i1", 6, "&HFFFFFF&")
    def move(t0, t1, small, name, col, right=False):
        if not right:
            S(t0, t1, para(0, 300, 620, 410, 30), "&H000000&", "&H40&", 12, r"\move(-620,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs54\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
        else:
            S(t0, t1, para(140, 300, 720, 410, 30), "&H000000&", "&H40&", 12, r"\move(580,0,0,0,0,120)\fad(0,150)")
            E(t0, t1, "count", r"{\an6\move(1000,325,690,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
            E(t0, t1, "count", r"{\an6\move(1000,375,690,375,0,120)\fs60\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    # 技①：物理法則の札 → 鬼がこわす（札がくだけて落ちる）
    move(GOENRYO, KOWASU, "技①", "…金棒は、ご遠慮ください", "&H30D0FF&")
    y = 1215; fs = 40; txt = "其の九　店のルールは、鬼にも効く"; w = int(fs * 0.95 * (len(txt))) + 40
    L0, L1 = GOENRYO + 1.0, SMASH2
    S(L0, L1, rect(360 - w // 2, y - 64, 360 - w // 2 + 260, y - 30), "&H1818C0&", "&H00&", 15, r"\fad(0,0)")
    T(360 - w // 2 + 130, y - 47, 24, "&HFFFFFF&", "当店の物理法則", L0, L1, 16, "", 0)
    S(L0, L1, rect(360 - w // 2, y - 30, 360 + w // 2, y + 34), "&HFFFFFF&", "&H00&", 15)
    T(360, y + 2, fs, "&H1818C0&", "其の九　{\\c&H101010&}店のルールは、鬼にも効く", L0, L1, 16, "", 0)
    for k in range(7):                                               # くだけた札のかけら
        x0 = 360 - w // 2 + k * w // 7; x1 = x0 + w // 7; dx = (k - 3) * 60; rot = (k - 3) * 25
        S(SMASH2, SMASH2 + 0.9, "m %d %d l %d %d l %d %d l %d %d" % (x0, y - 30, x1, y - 30 + (k % 2) * 12, x1 - 6, y + 34, x0 + 4, y + 34 - (k % 3) * 10),
          "&HFFFFFF&", "&H00&", 15, r"\org(%d,%d)\t(0,900,\frz%d\fsp0)\move(0,0,%d,260,0,900)\fad(0,300)" % ((x0 + x1) // 2, y, rot, dx))
    SFXT(380, 620, 200, "&HFFFFFF&", "バキィ！", SMASH2, 0.9, 8, "&H1818C0&")
    NOTE(360, 1200, "※物理法則が、効かない", SMASH2 + 0.4, ATATAME - 0.05, 40)
    move(ATATAME, NURUI, "技②", "…温めますか？", "&H30D0FF&")
    SFXT(380, 560, 180, "&H4060FF&", "ガアアア", NURUI, 0.9, -6, "&H000060&")
    NOTE(360, 1200, "※レイ、最大のピンチ", PINCH + 0.2, ONIWA1, 40)
    SFXT(380, 560, 120, "&HFFFFFF&", "パラパラ", ONIWA1 + 0.4, 0.7, -6, "&H404040&")
    SFXT(380, 600, 150, "&HFFFFFF&", "カン、カン", KIKANU - 0.3, 0.7, 6, "&H404040&")
    NOTE(360, 1200, "※ふつうの豆は、効かない", KIKANU + 0.2, ZAIKO, 40)
    NOTE(360, 1200, "※在庫：福豆 200袋", ZAIKO + 0.6, FINISH, 40)
    # 必殺（二人で）
    move(FINISH, KO, "必殺・二人で", "鬼は、外！！", "&H40A0FF&")
    SFXT(380, 560, 130, "&HFFFFFF&", "ババババババ", FINISH + 0.4, 1.6, -6, "&H404040&")
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.3, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※はじめての、二人の技", KO + 0.4, TSUYOI + 0.6, 40)
    NOTE(360, 1200, "※負けても、最強の風格", TSUYOI + 0.8, DAGA, 40)
    # ---- 組織図ふたたび：鬼に撃破 → 四天王、全員撃破
    STAMPED(100, STAMP, TEASER - 0.2)
    T(360, 1120, 64, "&H30D0FF&", "四天王、全員撃破", ZENIN, TEASER - 0.1, 17, big + r"\i1\fad(0,150)", 7, "&H000060&")
    T(360, 1200, 34, "&HFFFFFF&", "のこるは、首領だけ", ZENIN + 0.5, TEASER - 0.1, 17, r"\fad(150,150)", 3)
    # ---- 次回予告
    T(360, 90, 40, "&HC0C0C0&", "次回予告", TEASER + 0.1, END, 14, r"\fad(200,0)", 3)
    NOTE(360, 1060, "※ポイントカード、満タン", TEASER + 0.4, BOSS1, 38)
    T(360, 160, 84, "&H3030FF&", "首領、来店", JIKAI, END, 15, big + r"\i1", 8, "&HFFFFFF&")
    T(360, 240, 40, "&HFFFFFF&", "（ポイントを、使いに）", JIKAI + 0.4, END, 15, r"\fad(150,0)", 4)
    T(360, 1180, 110, "&H3030FF&", "つづく", TSUZUKU, END, 16, big + r"\i1", 8, "&HFFFFFF&")
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TSUZUKU + 0.3, END, 16, r"\fad(200,0)", 2)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1060 if not (ORG1 <= st_ < ONI1) else 1290 - 120
        if st_ >= YOKUARU - 0.01: y_ = 960
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, knock, slide, door_chime, bones = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.knock, K11.slide, K11.door_chime, K11.bones
def roar(sec=1.2):
    tt = R.tt(sec); return (R.lp(R.noise(sec), 420) * 1.4 + K11.sweep(110, 70, sec) * 0.5) * np.minimum(1, tt / 0.08) * np.exp(-tt / (sec * 0.6))
def shatter(): return K11.mx(R.hp(R.noise(0.5), 2500) * R.dec(0.5, 0.12) * 1.2, tone(3136, 0.4, 0.1) * 0.3, tone(4186, 0.3, 0.08) * 0.2)
def ding(): return K11.mx(tone(1800, 0.08, 0.02) * 0.5, R.hp(R.noise(0.03), 3000) * R.dec(0.03, 0.006) * 0.5)

def bgm():
    beat = 60 / 100; t = SLAM + 0.5; k = 0                          # 冒頭：重いドラム
    while t < VS - 0.1:
        add(R.lp(R.kick(70, 34, 0.5, 0.15), 600), t, 0.35 if k % 2 == 0 else 0.2)
        if k % 4 == 0: add(B.pad([B.nf("E2"), B.nf("B2"), B.nf("F3")], beat * 4, 500), t, 0.1)
        t += beat; k += 1
    add(X.braam(2.0, 36.7), VS, 0.5)
    beat = 60 / 172; t = FIGHT; k = 0                               # たたかい
    lead = ["E5", "G5", "B5", "E6", "D6", "B5", "A5", "B5", "C6", "B5", "A5", "G5", "F#5", "G5", "A5", "B5"]
    prog = ["E2", "C2", "D2", "B1"]
    while t < PINCH - 0.2:
        if not (SMASH2 - 0.2 <= t < SMASH2 + 0.4):
            add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
            if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
            add(B.chip(B.nf(prog[(k // 8) % 4]), 0.18, 0.5), t, 0.08)
            add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    beat = 60 / 150; t = PINCH; k = 0                               # ピンチ：短調
    pl = ["E5", "D#5", "E5", "F5", "E5", "D#5", "E5", "B4"]
    while t < ISSHO:
        add(R.lp(R.kick(80, 40, 0.3, 0.08), 900), t, 0.22 if k % 2 == 0 else 0.1)
        add(B.chip(B.nf("E2" if (k // 8) % 2 == 0 else "F2"), 0.16, 0.5), t, 0.09)
        add(B.chip(B.nf(pl[k % 8]), 0.16, 0.25), t, 0.05)
        t += beat; k += 1
    add(X.braam(1.4, 41.2), ISSHO, 0.35)                             # いっしょに → 逆転（はやい和風）
    beat = 60 / 184; t = FINISH; k = 0
    while t < KO - 0.05:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.22 if k % 2 == 0 else 0.06)
        add(K11.koto(["E5", "G5", "A5", "B5", "D6", "B5", "A5", "G5"][k % 8], 0.4), t, 0.09)
        if k % 4 == 0: add(B.chip(B.nf(["E3", "C3", "D3", "B2"][(k // 4) % 4]), 0.3, 0.5), t, 0.08)
        t += beat; k += 1
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    for k, n in enumerate(["A3", "E4", "A4", "C5", "B4", "A4"]): add(B.piano(B.nf(n), 1.6, 0.6), TSUYOI + 0.1 + 0.75 * k, 0.05)   # 鬼の風格：しずかに
    add(X.braam(2.4, 36.7), ORG2, 0.5)                               # 組織図 → 次回予告：不穏
    beat = 60 / 76; t = ORG2; k = 0
    while t < END - 0.05:
        if k % 4 == 0: add(B.pad([B.nf(n) for n in (("A1", "E2", "A#2") if t >= TEASER else ("A2", "E3", "A#3"))], beat * 4.2, 500), t, 0.12)
        if k % 2 == 0: add(R.lp(R.kick(60, 34, 0.6, 0.2), 500), t, 0.35)
        if k % 2 == 1 and t >= TEASER: add(R.lp(R.kick(60, 34, 0.4, 0.15), 500), t - beat * 0.35, 0.2)
        t += beat; k += 1
    for k, n in enumerate(["A3", "A#3", "E4", "A4"]): add(B.piano(B.nf(n), 1.6, 0.6), TEASER + 0.1 + 0.5 * k, 0.05)
    add(X.braam(2.0, 32.7), JIKAI, 0.5)

def build_sfx():
    bgm()
    add(K.whoosh(0.2), 0.0, 0.5)
    for a in (SLAM, SMASH2):
        add(bigthud(), a, 1.4); add(K.hit(2.4), a, 1.0); add(K11.crack(10), a + 0.02, 0.8); add(R.lp(R.noise(0.8), 300) * R.dec(0.8, 0.3), a + 0.05, 0.6)
    add(K.hit(1.2), REI1, 0.2); add(K11.drip(), REI1 + 0.5, 0.4)
    add(K.whoosh(0.5), ORG1 - 0.1, 0.3); add(K.hit(1.4), ORG1 + 0.3, 0.5)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.25, 0.8)
    add(K.hit(1.4), FIGHT, 0.7)
    add(K.whoosh(0.3), GOENRYO, 0.4); add(K11.pinpon(), GOENRYO + 1.0, 0.3)
    add(K.whoosh(0.6), KOWASU + 0.3, 0.4); add(shatter(), SMASH2 + 0.02, 0.7)
    add(K.whoosh(0.3), ATATAME, 0.4)
    add(roar(1.4), NURUI, 1.0); add(K.hit(1.8), NURUI + 0.3, 0.7)
    add(X.braam(1.2, 30.9), PINCH, 0.35)
    add(bones(0.5, 14, 4), ONIWA1 + 0.3, 0.4)
    for k in range(6): add(ding(), ONIWA1 + 0.6 + 0.08 * k, 0.4, 0.3 * (-1) ** k)
    for k in range(8): add(K11.softthud(), PINCH + 0.1 + 0.12 * k, 0.12)
    for k in range(10): add(K11.softthud(), ZAIKO - 1.0 + 0.16 * k, 0.15)
    add(K.whoosh(0.3), FINISH + 0.1, 0.5)
    for k in range(10): add(bones(0.4, 16, k + 3), FINISH + 0.3 + 0.25 * k, 0.5, 0.35 * (-1) ** k)
    add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5); add(bigthud(), KO + 0.35, 0.5)
    d1, d2 = door_chime(); add(d1, SARU + 0.5, 0.35); add(d2, SARU + 0.75, 0.35); add(slide(0.5), SARU + 0.5, 0.3)
    for k in range(6): add(K11.softthud(), SARU + 0.3 + 0.35 * k, 0.2)
    add(K.hit(2.2), STAMP, 0.9); add(K.hit(1.6), ZENIN, 0.6)
    add(K.whoosh(0.5), TEASER - 0.3, 0.4); add(X.tinnitus(1.0, 6000), TEASER + 0.6, 0.04)
    add(K.hit(1.8), JIKAI, 0.8); add(K.hit(2.0), TSUZUKU, 0.8)

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    # 二人の「鬼は、外！！」：レイの「…鬼は、外」の声を重ねる
    rl = [l for l in R.LINES if l[5] == "rei" and l[0] >= ONIWA1 - 0.01 and l[0] < KIKANU][0]
    sh = [l for l in R.LINES if l[5] == "shin" and l[0] >= FINISH - 0.01][0]
    a, b = R.n_(rl[0]), R.n_(rl[1]); seg = voice[a:b].copy(); o = R.n_(sh[0])
    voice[o:o + len(seg)] += seg * 1.1
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb12_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb12_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep12.mp4")
    src = os.path.join(HERE, "frames_KB12_post" if os.path.isdir(os.path.join(HERE, "frames_KB12_post")) else "frames_KB12", "%04d.png")
    hold = END - RENDER_END + 0.5
    fc = ("[0:v]tpad=stop_mode=clone:stop_duration=%.2f[b];"
          "[2:v]format=rgba,fade=in:st=%.2f:d=0.2:alpha=1,fade=out:st=%.2f:d=0.2:alpha=1[o1];"
          "[3:v]format=rgba,fade=in:st=%.2f:d=0.25:alpha=1[o2];[4:v]format=rgba,fade=in:st=%.2f:d=0.3:alpha=1[k];"
          "[b][o1]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c1];[c1][o2]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c2];"
          "[c2][k]overlay=x=0:y=0:enable='gte(t,%.2f)'[d];[d]ass=kb12_ui.ass[v]"
          % (hold, ORG1, ONI1 - 0.2, ORG2, TEASER, ORG1, ONI1, ORG2, TEASER, TEASER))
    org = os.path.join(HERE, "kb12_org.png"); org1 = org
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-framerate", str(FPS), "-i", org1,
                    "-loop", "1", "-framerate", str(FPS), "-i", org,
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb12_boss.png"),
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.75:level=false,aresample=48000",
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
