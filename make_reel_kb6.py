"""
make_reel_kb6.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第6話「パーツの多い客」（人体模型）
  1) --voice で声（kb6_voice.npy / kb6_lines.json）
  2) create_kb6.py → post_kb6.py（アニメ用の仕上げ：ブルーム＋輪郭のシャープ）で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋格ゲーUI＋字幕 → kb_ep6.mp4（--ui なら音と字幕だけ）
  第6話は「当店の物理法則」（其の一〜三）が起きるたびに札を出して、とんでも物理が「店のルール」だと分かるようにする
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from kb_lines import KB6 as LINES0
from kb6_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "jinzo": (2029042368, 2029042370, -0.02, 0.92, 1.2),    # 人体模型（澤原 玄二郎）：低くてていねい。カタコトに聞こえるようロボ声に加工
    "heart": (1878365377, 1878365377, 0.05, 1.1, 1.6),      # 心臓（コハク あまあま）：なぜか声がかわいい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "jinzo": (0, 0, 1.25, 0.18), "heart": (0, 0, 1.15, 0.05)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("新人", "しんじん"), ("袋", "ふくろ"), ("経費", "けいひ"), ("深夜", "しんや"), ("全部", "ぜんぶ"), ("ルール6", "るーるろく"),
             ("198円", "ひゃくきゅうじゅうはちえん"), ("頭ヲ", "アタマヲ"), ("来マス", "キマス"), ("オ礼", "オレイ"), ("お客", "おきゃく"), ("入れ", "いれ")]
VOICE_NPY = os.path.join(HERE, "kb6_voice.npy"); LINES_JSON = os.path.join(HERE, "kb6_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},66,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},66,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: jinzo,{f},74,&H00E0F0FF,&H00E0F0FF,&H00303080,&H00000000,-1,0,0,0,100,100,3,0,1,8,0,5,16,16,0,1\n"
    "Style: heart,{f},80,&H00B070FF,&H00B070FF,&H00FFFFFF,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# 時刻（create_kb6.py と同じ値）
BAG_T = BAG + 0.1
POP, LAND, ROLL_END = BOWL + 0.3, BOWL + 0.55, SCAN - 0.15
SUCK_N = 11
LEAVE = BYE + 1.2

def hp_jinzo(t):
    h = 100.0
    if t >= BAG_T + 0.3: h -= 25          # 脚（ロケットパンチ）を袋にとられた
    if t >= SCAN: h -= 30                  # ¥198 で止められた
    if t >= KO: h = max(0.0, 45 - 45 * (t - KO) / 0.2)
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
    def NOTE(x, y, txt, t0, t1, fs=40):                                   # 状況の説明（黄色い札）
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def LAW(n, txt, t0, t1):
        """当店の物理法則（赤い札）：とんでも物理が起きた瞬間に出す。下の字幕とかぶらない位置"""
        y = 1215; fs = 40; w = int(fs * 0.95 * (len(txt) + 4)) + 40
        bounce = r"\fscx150\fscy60\t(0,80,\fscx85\fscy125)\t(80,170,\fscx105\fscy95)\t(170,240,\fscx100\fscy100)\fad(0,150)"
        S(t0, t1, rect(360 - w // 2, y - 64, 360 - w // 2 + 260, y - 30), "&H1818C0&", "&H00&", 15, r"\fad(0,150)")
        T(360 - w // 2 + 130, y - 47, 24, "&HFFFFFF&", "当店の物理法則", t0, t1, 16, r"\fad(0,150)", 0)
        S(t0, t1, rect(360 - w // 2, y - 30, 360 + w // 2, y + 34), "&HFFFFFF&", "&H00&", 15, r"\fad(0,150)")
        S(t0, t1, rect(360 - w // 2, y - 30, 360 + w // 2, y + 34), "&H1818C0&", "&HFF&", 15, r"\bord4\3c&H1818C0&\fad(0,150)")
        T(360, y + 2, fs, "&H1818C0&", "其の%s　{\\c&H101010&}%s" % (n, txt), t0, t1, 16, bounce, 0)
    # ---- 上の帯（ずっと出しておく）
    for a_, b_ in ((0.0, VS), (KO + 1.4, END)):
        S(a_, b_, rect(0, 0, 720, 56), "&H101010&", "&H40&", 10)
        E(a_, b_, "count", r"{\an4\pos(18,28)\fs30\c&HFFFFFF&\bord0}深夜2時のコンビニ{\c&H60FF60&}　ルール6", 11)
    # ---- 0秒目：落とし物が3回はねる（其の一）
    for k, tb in enumerate((0.3, 0.58, 0.82)):
        SFXT((560, 200, 520)[k], (720, 640, 860)[k], 110, "&H8060FF&", "ボヨン", tb, 0.45, (-10, 8, -6)[k], "&H300030&")
    LAW("一", "落とし物は、3回はねる", 0.3, 2.6)
    SFXT(360, 600, 120, "&HFFFFFF&", "パシッ", CATCH, 0.5, 6)
    # ---- マニュアル（ルール6）：拾った瞬間に出す
    R0, R1 = OTOSHI + 0.15, ARIGATO + 1.1
    S(R0, R1, rect(40, 120, 680, 340), "&HF4F8FA&", "&H10&", 11, pop + r"\fad(0,150)")
    S(R0, R1, rect(40, 120, 680, 175), "&H2A7A1E&", "&H00&", 12, pop + r"\fad(0,150)")
    T(360, 148, 34, "&HFFFFFF&", "深夜勤務マニュアル", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 210, 40, "&H303030&", "ルール6", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(360, 275, 32, "&H2020D0&", "客の落とし物を、拾ってはいけない", R0, R1, 13, pop + r"\fad(0,150)", 0)
    T(580, 360, 70, "&H2020F0&", "違反", VIOL, R1, 14, r"\frz-14\fscx260\fscy260\t(0,120,\fscx100\fscy100)\fad(0,150)", 6, "&HFFFFFF&")
    # ---- お礼＝全パーツ
    SFXT(360, 560, 160, "&H30D0FF&", "バラッ！", BURST, 0.8, -8, "&H0040A0&")
    NOTE(360, 1200, "※お礼 ＝ 全パーツ", BURST + 0.25, IRANAI + 0.6, 44)
    SFXT(360, 700, 140, "&HFFFFFF&", "ガラガラ", RAIN + 0.15, 0.7, 6)
    # ---- VS
    S(VS, FIGHT, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 11)
    S(VS, FIGHT, "m 0 0 l 720 0 l 720 560 l 0 720", "&H30A040&", "&H40&", 12, r"\move(-720,0,0,0,0,180)")
    S(VS, FIGHT, "m 0 720 l 720 560 l 720 1280 l 0 1280", "&H5050C0&", "&H40&", 12, r"\move(720,0,0,0,0,180)")
    T(220, 420, 58, "&HFFFFFF&", "深夜バイト　レイ", VS + 0.15, FIGHT, 14, r"\fad(100,0)", 6, "&H104010&")
    T(480, 900, 58, "&HFFFFFF&", "異形　人体模型", VS + 0.3, FIGHT, 14, r"\fad(100,0)", 6, "&H202060&")
    T(480, 975, 32, "&HFFFFFF&", "（パーツ 20点）", VS + 0.45, FIGHT, 14, r"\fad(100,0)", 4, "&H202060&")
    T(360, 660, 150, "&H30E0FF&", "VS", VS + 0.35, FIGHT, 15, big + r"\i1", 9, "&H000000&")
    T(360, 560, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.6, 15, big + r"\i1\fad(0,150)", 9, "&H0000A0&")
    # ---- HP
    t = FIGHT; step = 1 / 24; END_HP = KO + 1.4
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_jinzo(t)
        S(t, t1, para(20, y0 - 4, 344, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(24, y0, 340, y1), "&H30E070&", "&H00&", 12)
        xa, xb = 380, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30D0FF&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(120, 130, 30, "&HFFFFFF&", "レイ", FIGHT, END_HP, 13, "", 3)
    T(600, 130, 30, "&HFFFFFF&", "人体模型", FIGHT, END_HP, 13, "", 3)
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
    move(REASM, MACHIGAE - 0.05, "異形の技", "再組立", "&HE0E0E0&", True)
    move(PUNCH, BAG - 0.05, "異形の技", "ロケットパンチ", "&HE0E0E0&", True)
    move(BAG, BOWL - 0.05, "技①", "レジ袋", "&H30D0FF&")
    move(BOWL, SCAN - 0.05, "異形の技", "頭ボウリング", "&HE0E0E0&", True)
    move(SCAN, HISSATSU - 0.1, "技②", "バーコード", "&H30E0FF&")
    move(HISSATSU, KO - 0.1, "必殺", "全部、袋詰め", "&H40C0FF&")
    # ---- 戦いの説明
    SFXT(360, 600, 130, "&HFFFFFF&", "ガシャン", REASM + 0.5, 0.6, -6)
    NOTE(360, 1200, "※頭が腰、うでが脚", MACHIGAE + 0.1, PUNCH, 44)
    NOTE(360, 1200, "※パンチだけど、脚", PUNCH + 0.2, BAG, 44)
    SFXT(380, 620, 160, "&H30D0FF&", "スポン！", BAG_T + 0.15, 0.7, 8, "&H0040A0&")
    LAW("二", "レジ袋には、なんでも入る", BAG_T + 0.2, BOWL - 0.1)
    SFXT(360, 860, 140, "&HFFFFFF&", "ゴロゴロ", LAND, 0.9, -6)
    SFXT(360, 640, 170, "&H30E0FF&", "ピッ", SCAN, 0.7, 8, "&H004060&")
    LAW("三", "値段がつくと、止まる", SCAN + 0.15, HISSATSU - 0.1)
    SFXT(360, 640, 150, "&HFFFFFF&", "ズゾゾゾ", SUCK, 1.2, -6, "&H600000&")
    S(KO, KO + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 16)
    SFXT(360, 860, 160, "&HFFFFFF&", "キュッ", KO, 0.6, 8)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO + 0.05, KO + 1.6, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    # ---- レシート
    R0 = RECEIPT; R1 = DOUSHIYO
    S(R0, R1, rect(150, 110, 570, 680), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    rows = [("深夜2時のコンビニ", 36, 160), ("ご来店ありがとうございます", 22, 205), ("2:47  レジ#2  担当 レイ", 22, 240),
            ("人体模型（頭）　　　¥198", 28, 300), ("人体模型（その他）　 ¥0", 28, 342), ("レジ袋（特大）　　　 ¥5", 28, 384), ("心臓　　　　　おあずかり", 28, 426),
            ("――――――――――――", 24, 462), ("合計　¥203", 42, 509), ("お支払い　経費", 28, 564), ("物理法則　適用 3件", 22, 604), ("ポイント　0", 22, 640)]
    for k, (txt, fs, y) in enumerate(rows):
        E(R0, R1, "count", r"{\an5\move(360,%d,360,%d,0,400)\fs%d\c&H202020&\bord0\fad(0,200)}%s" % (y - 560, y, fs, txt), 14)
    SFXT(360, 560, 150, "&H8060FF&", "♡", DOKI, 0.9, 0, "&HFFFFFF&")
    NOTE(360, 1200, "※中身は全部、袋の中", DOUSHIYO + 0.3, DOKI, 40)
    for k in range(5): SFXT((300, 420, 330, 440, 360)[k], (860, 820, 780, 740, 700)[k], 90, "&HFFFFFF&", "ぴょん", BYE + 0.38 * k + 0.1, 0.4, (-8, 8, -6, 6, 0)[k])
    NOTE(360, 1200, "※袋ごと、自分で帰った", BYE + 1.9, SHINYA, 40)
    # ---- 翌日 → また来た（最初にもどる）
    T(360, 560, 90, "&HFFFFFF&", "翌日", TAG, TAG_IN, 15, pop + r"\fad(80,80)", 7)
    T(360, 670, 56, "&H60FF60&", "AM 2:00", TAG + 0.1, TAG_IN, 15, pop + r"\fad(80,80)", 5)
    # ---- 次の客（最後のカットに小さく重ねる）
    V0 = TAG_IN + 0.2
    S(V0, END, rect(40, 92, 680, 330), "&H101010&", "&H50&", 15, r"\fad(150,0)")
    E(V0, END, "count", r"{\an5\pos(360,128)\fs34\c&HFFFFFF&\bord3\fad(150,0)}次に来る客、コメントで決めて", 16)
    for k, (txt, col) in enumerate(VOTE):
        y_ = 180 + k * 52
        S(V0 + 0.1 * k, END, rect(70, y_ - 22, 650, y_ + 22), col, "&H10&", 16, r"\fad(150,0)")
        E(V0 + 0.1 * k, END, "count", r"{\an4\pos(130,%d)\fs34\c&HFFFFFF&\3c&H303030&\bord3\fad(150,0)}%s" % (y_, txt), 17)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        ex = r"\fscx150\fscy150\t(0,120,\fscx100\fscy100)" if who == "heart" else ""
        E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)%s}%s" % (ex, text), 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

VOTE = (("A　トイレの花子さん", "&H3030B0&"), ("B　雪女", "&HB08030&"), ("C　ドッペルゲンガー", "&H308030&"))
VOTE_EMOJI = ("🚽", "❄️", "👥")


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
def boing(f0=180, sec=0.4):                                             # ボヨン（ゴムまり）
    tt = R.tt(sec); f = f0 * (1 + 0.6 * np.exp(-tt / 0.05)) * (1 + 0.12 * np.sin(2 * np.pi * 14 * tt))
    return mx(np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-tt / 0.14), 0.6 * R.lp(R.kick(120, 50, 0.15, 0.04), 600))
def clack(): return mx(R.hp(R.noise(0.05), 1200) * R.dec(0.05, 0.012) * 0.8, tone(900, 0.08, 0.02) * 0.5, tone(1400, 0.06, 0.015) * 0.3)
def bones(sec=0.8, n=22, seed=6):                                       # ガラガラ（骨）
    rng = np.random.default_rng(seed); out = np.zeros(R.n_(sec))
    for k in range(n):
        o = int(rng.uniform(0, sec - 0.1) * SR); c = clack() * rng.uniform(0.3, 1.0); out[o:o + len(c)] += c[:len(out) - o]
    return out
def magnet(): return mx(sweep(300, 1600, 0.12, 0.08) * 0.4, clack() * 1.2)
def chiin(): return mx(tone(1568, 1.4, 0.6) * 0.6, tone(2350, 1.0, 0.4) * 0.3, tone(3920, 0.6, 0.2) * 0.15)   # ちーん
def rocket(sec=0.7):
    tt = R.tt(sec); return R.bp(R.noise(sec), 300, 3000) * np.minimum(1, tt / 0.05) * np.exp(-tt / 0.4) * 1.2 + sweep(200, 900, sec, 0.3) * 0.3
def gulp(): return mx(sweep(500, 140, 0.18, 0.08) * 0.8, R.lp(R.kick(140, 60, 0.12, 0.04), 800) * 0.6)       # スポン
def roll(sec):
    tt = R.tt(sec); return R.lp(R.noise(sec), 300) * (0.7 + 0.3 * np.sin(2 * np.pi * 9 * tt)) * np.minimum(1, np.minimum(tt / 0.05, (sec - tt) / 0.1))
def beep(): return mx(tone(2700, 0.14) * 0.6, tone(5400, 0.14) * 0.1)                                        # ピッ
def tape_stop(sec=0.5): return sweep(600, 40, sec) * 0.5                                                      # 止まる
def suction(sec):
    tt = R.tt(sec); return R.bp(R.noise(sec), 250, 2500) * np.minimum(1, tt / 0.15) * np.minimum(1, (sec - tt) / 0.1) * (0.8 + 0.2 * np.sin(2 * np.pi * 7 * tt))
def knot(): return mx(sweep(900, 2400, 0.12, 0.05) * 0.6, R.hp(R.noise(0.08), 3000) * R.dec(0.08, 0.02) * 0.5)  # キュッ
def printer(sec=0.8):
    tt = R.tt(sec); return R.bp(R.noise(sec), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt))) * 0.4 * np.minimum(1, (sec - tt) / 0.05)
def door_chime(): return tone(1319, 0.5, 0.25) * 0.7, tone(1047, 0.9, 0.4) * 0.7
def ko_bell(): return sum(np.sin(2 * np.pi * f * R.tt(2.0)) * np.exp(-R.tt(2.0) / 0.8) / (1 + k) for k, f in enumerate([880.0, 1320.0, 2210.0]))
def twinkle():
    out = np.zeros(R.n_(1.2))
    for k, f in enumerate([2093, 2637, 3136, 4186]):
        c = tone(f, 0.6, 0.18); o = R.n_(0.07 * k); out[o:o + len(c)] += c[:len(out) - o]
    return out * 0.6
def robo_fx(x):
    """人体模型の声：軽いリングモジュレーション＋短いくし形フィルタ（プラスチックっぽい響き）"""
    tt = np.arange(len(x)) / SR
    ring = x * np.sin(2 * np.pi * 75 * tt)[:, None] if x.ndim == 2 else x * np.sin(2 * np.pi * 75 * tt)
    d = int(0.004 * SR); comb = np.zeros_like(x); comb[d:] = x[:-d]
    return 0.75 * x + 0.35 * ring + 0.35 * comb

def bgm():
    add(hum(VS), 0.0, 0.04)
    add(B.pad([B.nf("C3"), B.nf("E3"), B.nf("G#3")], 1.6, 600), HOOK, 0.08)
    # 0〜VS：とぼけたピチカート（ギャグ）
    beat = 60 / 132; t = 0.25; k = 0
    lo = ["C3", "G2", "A2", "E2"]; mel = ["E5", "G5", "C6", None, "B5", "G5", "E5", None, "F5", "A5", "C6", None, "B5", "D6", "G5", None]
    while t < VS - 0.2:
        if BURST <= t < RULE6 - 0.2: t += beat; k += 1; continue
        if k % 2 == 0: add(B.chip(B.nf(lo[(k // 4) % 4]), 0.15, 0.5), t, 0.07)
        if mel[k % 16]: add(B.piano(B.nf(mel[k % 16]), 0.4, 0.3), t, 0.05, 0.15 * (-1) ** k)
        t += beat; k += 1
    add(X.braam(2.0, 36.0), VS, 0.5)
    beat = 60 / 168; t = FIGHT; k = 0
    lead = ["E5", "G5", "B5", "E6", "D6", "B5", "A5", "B5", "C6", "B5", "A5", "G5", "F#5", "G5", "A5", "B5"]
    prog = [("E2", None), ("C2", None), ("D2", None), ("B1", None)]
    while t < KO - 0.05:
        if MACHIGAE <= t < PUNCH or SCAN <= t < NEDAN + 1.2: t += beat; k += 1; continue   # 「止まる」とBGMも止まる
        lo_ = prog[(k // 8) % 4][0]
        add(R.lp(R.kick(90, 45, 0.25, 0.07), 1000), t, 0.2 if k % 2 == 0 else 0.0)
        if k % 4 == 2: add(R.hp(R.noise(0.1), 1800) * R.dec(0.1, 0.03), t, 0.08)
        add(B.chip(B.nf(lo_), 0.18, 0.5), t, 0.08)
        add(B.chip(B.nf(lead[k % 16]), 0.2, 0.25), t, 0.06, 0.2 * (-1) ** k)
        t += beat; k += 1
    for j, n in enumerate(["C5", "E5", "G5", "C6"]): add(B.chip(B.nf(n), 0.3 if j < 3 else 0.9, 0.3), KO + j * 0.16, 0.08)
    beat = 60 / 96; t = RECEIPT; k = 0
    prog = [("F2", ("A3", "C4", "E4")), ("E2", ("G3", "B3", "D4")), ("D2", ("F3", "A3", "C4")), ("C2", ("E3", "G3", "B3"))]
    while t < TAG - 0.2:
        lo_, ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch], beat * 4.2, 900), t, 0.09)
        add(B.piano(B.nf(ch[k % 3]) * 2, 1.0, 0.5), t, 0.045)
        t += beat; k += 1
    B.lofi_drums(add, RECEIPT, TAG - 0.2, 96, 0.7)

def build_sfx():
    bgm()
    # 心臓が3回はねる（最初と最後のループ）
    for tb, f in ((0.3, 200), (0.58, 230), (0.82, 260)): add(boing(f), tb, 0.6)
    add(K.whoosh(0.2), CATCH - 0.1, 0.3); add(clack(), CATCH, 0.4)
    for s in (0.0, 0.5, 1.0, 1.5): add(clack(), s + 0.02, 0.35)                 # 台座でピョン
    for s in (TAG_IN, TAG_IN + 0.5, TAG_IN + 1.0, TAG_IN + 1.5): add(clack(), s + 0.02, 0.35)
    for k in range(3): add(G6.heart(), 0.0 + 0.45 * k, 0.25)                    # ドクン
    add(G6.buzzer(0.5), VIOL, 0.35); add(K.hit(1.2), VIOL, 0.5)
    add(K.hit(1.6), BURST, 0.7); add(bones(0.5, 14, 1), BURST, 0.6)
    for k in range(6): add(K.whoosh(0.25), BURST + 0.12 * k, 0.25, 0.4 * (-1) ** k)
    add(bones(0.9, 30, 2), RAIN + 0.1, 0.8); add(R.lp(R.kick(80, 40, 0.4, 0.1), 600), RAIN + 0.35, 0.8)
    add(K.whoosh(0.3), VS + 0.1, 0.5); add(K.hit(1.6), VS, 0.7); add(K.hit(1.8), VS + 0.35, 0.8)
    add(K.hit(1.4), FIGHT, 0.7); add(K.hit(2.0), FIGHT + 0.3, 0.9)
    for k in range(12): add(magnet(), REASM + 0.06 * k + 0.45, 0.45, 0.3 * (-1) ** k)
    add(chiin(), MACHIGAE + 0.1, 0.35)
    add(rocket(0.8), PUNCH, 0.7); add(K.whoosh(0.4), PUNCH + 0.2, 0.5)
    add(gulp(), BAG_T + 0.05, 0.9); add(gulp(), BAG_T + 0.15, 0.7)
    add(K.whoosh(0.3), POP, 0.5); add(clack(), LAND, 0.8); add(roll(ROLL_END - LAND + 0.2), LAND, 0.6)
    add(beep(), SCAN, 0.9); add(tape_stop(0.5), SCAN + 0.02, 0.5); add(K.hit(1.0), SCAN, 0.4)
    add(suction(KO - SUCK), SUCK, 0.8)
    for k in range(SUCK_N): add(gulp(), SUCK + 0.07 * k + 0.42, 0.45, 0.2 * (-1) ** k)
    add(knot(), KO, 0.9); add(K.hit(2.2), KO, 0.9); add(ko_bell(), KO, 0.5)
    add(printer(0.8), RECEIPT, 0.5)
    for k in range(2): add(G6.heart(), DOKI + 0.3 * k, 0.6)
    add(twinkle(), DOKI, 0.35)
    for k in range(6): add(boing(150, 0.3), BYE + 0.38 * k + 0.36, 0.3)         # 袋がぴょんぴょん
    for k, s in enumerate((0.35, 0.65, 0.95, 1.25)): add(boing(260, 0.25), LEAVE + s, 0.25)   # 心臓もついていく
    a, b = door_chime(); add(a, BYE + 2.0, 0.4); add(b, BYE + 2.32, 0.4)
    add(K.hit(1.0), TAG, 0.35)
    add(X.tinnitus(1.0, 5400), TAG_IN, 0.03)


def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb6_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb6_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep6.mp4")
    em = []
    for nm, ch in zip("abc", VOTE_EMOJI):
        pth = os.path.join(HERE, "kb6_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = TAG_IN + 0.2
    ys = [int((180 + 52 * k) * 1.5) - 30 for k in range(3)]
    fc = ("[0:v]ass=kb6_ui.ass[v0];"
          "[2:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=60:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=880:y=%d:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.1, T0 + 0.2, ys[0], T0, ys[1], T0 + 0.1, ys[2], T0 + 0.2))
    src = os.path.join(HERE, "frames_KB6_post" if os.path.isdir(os.path.join(HERE, "frames_KB6_post")) else "frames_KB6", "%04d.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.84:level=false,aresample=48000",
                    "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        jz_t = [l[0] for l in R.LINES if l[5] == "jinzo"]
        _add = R.add
        def add_fx(sig, t, gain=1.0, pan=0.0):
            if any(abs(t - m) < 0.6 for m in jz_t): sig = robo_fx(sig)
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
