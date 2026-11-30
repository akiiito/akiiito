"""
make_reel_gk6.py ― 学園デスゲーム『出席番号13番』アフターストーリー「16時45分の怪物」（ユイに入れたルート）
  1) --voice で声（gk5_voice.npy / gk5_lines.json）
  2) create_gk5.py → post_gk5.py で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋字幕 → gk_ep5.mp4
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
from gk_lines import GK6 as LINES0
from gk6_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "ren": (1368642336, 1368642336, 0.0, 1.0, 1.0),       # あなた
    "ann": (345585728, 345585728, -0.03, 0.92, 0.85),     # 放送の声
    "yui": (1717361472, 1717361472, 0.0, 1.0, 1.15),      # ユイ
    "kaito": (593129376, 593129376, 0.0, 1.05, 1.25),     # カイト
    "sae": (1325133120, 1325133120, 0.0, 1.0, 0.9),       # 委員長サエ
    "mio": (888753760, 888753760, 0.0, 1.1, 1.3),         # 消えていく女子
    "b2": (604166016, 604166016, 0.0, 1.05, 1.2),         # 消えていく男子
    "mon": (1717361472, 1717361472, -0.12, 0.85, 0.6),    # 化け物（ユイの声が低く歪む）
})
R.VOICE.update({"ren": (0, 0, 1.1, 0.04), "ann": (0, 0, 1.0, 0.2), "yui": (0, 0, 1.1, 0.05), "kaito": (0, 0, 1.1, 0.05), "sae": (0, 0, 1.0, 0.06), "mio": (0, 0, 1.1, 0.03), "b2": (0, 0, 1.1, 0.03), "mon": (0, 0, 1.3, 0.35)})
R.SPK_REF_TEXT[:] = ["今日の放課後、少しだけ話せる", "写真、見せてくれる", "ううん、なんでもない", "また明日ね", "窓の外、きれいだね"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("2年B組", "にねんびーぐみ"), ("準備室", "じゅんびしつ"), ("火事", "かじ"), ("味方", "みかた"), ("13番", "じゅうさんばん"), ("11番", "じゅういちばん"), ("12番", "じゅうにばん"), ("14番", "じゅうよんばん"), ("10秒", "じゅうびょう"), ("透けてる", "すけてる"), ("一緒", "いっしょ"), ("機能", "きのう"), ("削除", "さくじょ"), ("権限", "けんげん"), ("移行", "いこう"), ("異世界", "いせかい"), ("消失", "しょうしつ"), ("登録", "とうろく"), ("1発", "いっぱつ"), ("1票", "いっぴょう"), ("15人", "じゅうごにん"), ("名札", "なふだ"), ("塗りつぶされてる", "ぬりつぶされてる"), ("正解", "せいかい"), ("違反", "いはん"), ("3人", "さんにん"), ("規約違反", "きやくいはん"), ("検知", "けんち"), ("管理者", "かんりしゃ"), ("白石", "しらいし"), ("蓮", "れん"), ("出席簿", "しゅっせきぼ"), ("日直", "にっちょく"), ("一年", "いちねん"), ("委員長", "いいんちょう"), ("黒い枠", "くろいわく"), ("席", "せき"), ("出ろ", "でろ"), ("出口", "でぐち"), ("出られない", "でられない"), ("戻ってる", "もどってる"), ("戻る", "もどる"), ("死んでた", "しんでた"), ("動かない", "うごかない"), ("仕組んだ", "しくんだ"), ("最後", "さいご"), ("放送", "ほうそう"), ("選んで", "えらんで"), ("残る", "のこる"), ("来た", "きた"), ("帰れる", "かえれる"), ("気づけたら", "きづけたら"), ("借りる", "かりる"), ("母さん", "かあさん"), ("起立", "きりつ"), ("礼", "れい"), ("16時44分", "じゅうろくじよんじゅうよんぷん"), ("仕事", "しごと"), ("投票", "とうひょう")]
VOICE_NPY = os.path.join(HERE, "gk6_voice.npy"); LINES_JSON = os.path.join(HERE, "gk6_lines.json")


STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: ren,{f},68,&H00FFFFFF,&H00FFFFFF,&H00202020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: yui,{f},68,&H00E8D0FF,&H00E8D0FF,&H00502040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kaito,{f},68,&H00FFE0B0,&H00FFE0B0,&H00402010,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: mio,{f},64,&H00C0E0FF,&H00C0E0FF,&H00203040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: b2,{f},70,&H00B0C8FF,&H00B0C8FF,&H00102040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: sae,{f},66,&H00D0FFD8,&H00D0FFD8,&H00204020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: ann,{f},60,&H00FFE8A0,&H00FFE8A0,&H00402000,&H00000000,-1,0,0,0,100,100,1,0,1,7,0,5,16,16,0,1\n"
    "Style: mon,{f},72,&H002020E8,&H002020E8,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: yuipa,{f},60,&H00E8D0FF,&H00E8D0FF,&H00402000,&H00000000,-1,0,0,0,100,100,1,0,1,7,0,5,16,16,0,1\n"
    "Style: hook,{f},58,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,7,0,5,20,20,0,1\n"
    "Style: hud,{f},26,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,2,0,5,0,0,0,1\n"
    "Style: card,{f},44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,20,20,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")


def build_ui(path):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    big = r"\fscx180\fscy180\t(0,110,\fscx100\fscy100)"
    band = lambda t0, t1, y0, y1: S(t0, t1, rect(0, y0, 720, y1), "&H000000&", "&H60&", 11, r"\fad(80,250)")
    ring = r"{\an7\pos(0,0)\p1\1a&HFF&\3c&H2020F0&\bord7\shad0\fad(80,200)\org(%d,%d)\fscx150\fscy150\t(0,160,\fscx100\fscy100)}m %d %d b %d %d %d %d %d %d b %d %d %d %d %d %d b %d %d %d %d %d %d b %d %d %d %d %d %d{\p0}"
    def circle(t0, t1, cx, cy, r):
        k = int(r * 0.552)
        E(t0, t1, "shape", ring % (cx, cy, cx, cy - r, cx + k, cy - r, cx + r, cy - k, cx + r, cy, cx + r, cy + k, cx + k, cy + r, cx, cy + r,
                                   cx - k, cy + r, cx - r, cy + k, cx - r, cy, cx - r, cy - k, cx - k, cy - r, cx, cy - r), 12)
    def gl(t0, t1, x, y, fs, text, layer=12, extra=""):
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&H3030FF&\3c&H3030FF&\bord0\alpha&H60&%s}%s" % (x - 7, y + 2, fs, extra, text), layer)
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&HFFFF30&\3c&HFFFF30&\bord0\alpha&H60&%s}%s" % (x + 7, y - 2, fs, extra, text), layer)
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&HFFFFFF&\3c&H000000&\bord5%s}%s" % (x, y, fs, extra, text), layer + 1)
    def fukusen(t0, t1, n, l1, l2, y=250):
        band(t0, t1, y - 95, y + 130)
        E(t0, t1, "count", r"{\an5\pos(360,%d)\fs40\c&H30E0FF&\3c&H000000&\bord4%s\fad(0,200)}伏線回収%s" % (y - 55, pop, n), 13)
        E(t0 + 0.2, t1, "count", r"{\an5\pos(360,%d)\fs34\c&HDDDDDD&\3c&H000000&\bord4\fad(100,200)}%s" % (y + 5, l1), 12)
        E(t0 + 0.55, t1, "count", r"{\an5\pos(360,%d)\fs46\c&HFFFFFF&\3c&H000000&\bord5%s\fad(0,200)}%s" % (y + 70, pop, l2), 13)
    def slash_arc(t0, a):
        """斬撃の白い弧（0.18秒）"""
        if a == 0: d = "m 620 260 b 520 520 330 760 90 900 l 120 860 b 330 720 500 500 600 250"
        elif a == 1: d = "m 100 300 b 260 560 470 780 650 940 l 610 960 b 440 800 240 580 80 320"
        else: d = "m 660 420 b 480 520 280 640 60 700 l 80 660 b 290 600 470 490 640 400"
        S(t0, t0 + 0.2, d, "&HFFFFFF&", "&H00&", 14, r"\blur2\fad(0,120)")
        S(t0, t0 + 0.2, d, "&HFFE8C0&", "&H40&", 13, r"\blur9\fad(0,120)")
    # 前回の選択
    E(0.0, SPLIT, "card", r"{\an8\pos(360,64)\fs26\c&HDDDDDD&\3c&H000000&\bord3}前回、あなたは{\c&H3030FF&}「ユイ」{\c&HDDDDDD&}に入れた", 10)
    # 顔が裂ける → 不正解
    S(SPLIT, SPLIT + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 14)
    band(SPLIT, GROWN, 380, 560)
    E(SPLIT, GROWN, "count", r"{\an5\pos(360,470)\fs150\c&H1818E0&\3c&HFFFFFF&\bord7\frz-4%s\fad(0,200)}不正解" % big, 13)
    gl(GROW + 0.3, GROWN, 360, 640, 40, "間違えたら、投票した人から――", 12, r"\fad(80,100)")
    # BATTLE START
    S(BATTLE, BATTLE + 0.07, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H30&", 14)
    band(BATTLE, BATTLE + 1.6, 400, 600)
    E(BATTLE, BATTLE + 1.6, "count", r"{\an5\pos(360,470)\fs104\c&H20D0FF&\3c&H101010&\bord8\frz5%s\fad(0,200)}BATTLE" % big, 13)
    E(BATTLE + 0.15, BATTLE + 1.6, "count", r"{\an5\pos(360,560)\fs70\c&HFFFFFF&\3c&H101010&\bord7%s\fad(0,200)}START" % big, 13)
    E(BATTLE + 1.0, RULE, "card", r"{\an8\pos(360,64)\fs28\c&HDDDDDD&\3c&H000000&\bord3\fad(200,300)}出席番号13番　{\c&HFFFFFF&\fs40}AFTER STORY「16時45分の怪物」", 10)
    # 伏線回収①：第1話のルール
    fukusen(RULE, ATK2 - 0.1, "①", "第1話のルール", "「間違えたら、投票した人から消える」")
    E(RULE + 1.4, ATK2 - 0.1, "count", r"{\an5\pos(360,420)\fs40\c&H3030FF&\3c&H000000&\bord4%s}投票したのは――俺" % pop, 13)
    # 伏線回収②：母さんの白い菊（LINEの通知）
    fukusen(FLOWER + 0.6, BLADE, "②", "第4話の、母さんのLINE", "「白い菊にしたよ」", y=250)
    S(FLOWER + 1.2, BLADE, rect(70, 440, 650, 560), "&HF4F4F4&", "&H10&", 12, r"\fad(150,200)\move(0,-60,0,0,0,200)")
    E(FLOWER + 1.2, BLADE, "card", r"{\an7\pos(95,452)\fs24\c&H3AB54A&\fad(150,200)\move(95,392,95,452,0,200)}LINE　{\c&H555555&}母さん", 13)
    E(FLOWER + 1.2, BLADE, "card", r"{\an7\pos(95,490)\fs30\c&H202020&\fad(150,200)\move(95,430,95,490,0,200)}あなた、好きだったでしょ", 13)
    # 刃
    E(BLADE, BLADE + 1.1, "count", r"{\an5\pos(360,330)\fs96\c&HFFFFFF&\3c&HFFB060&\bord6\blur1%s\fad(0,250)}白菊の刃" % big, 13)
    for k, s_ in enumerate(SLASH):
        slash_arc(s_ - 0.02, k % 3)
        E(s_, s_ + 0.45, "count", r"{\an5\pos(%d,%d)\fs120\c&HFFFFFF&\3c&H101010&\bord7\frz%d%s\fad(0,150)}斬" % ((520, 300, 470)[k], (330, 420, 300)[k], (-10, 8, -6)[k], big), 14)
    # 伏線回収③：止まった時計＝心臓
    circle(CORE + 0.3, FINAL, 365, 718, 215)
    fukusen(CORE + 0.3, FINAL - 0.1, "③", "第1話から止まっていた時計", "16:44は、こいつの心臓だった", y=230)
    # とどめ：16:45
    S(FINAL, FINAL + 0.1, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H00&", 14)
    gl(FINAL + 0.05, BURN + 1.4, 360, 330, 150, "16:45", 13, big)
    E(FINAL + 0.4, BURN + 1.4, "count", r"{\an5\pos(360,460)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(100,300)}止まっていた時間を、斬った", 13)
    # 伏線回収④：日直 13番
    circle(NICHOKU + 0.55, NICHOKU + 1.75, 375, 715, 230)
    fukusen(NICHOKU + 0.4, KIRI - 0.05, "④", "第1話から黒板に残っていた「日直 13番」", "日直の最後の仕事＝号令", y=230)
    E(KIRI, KIRI + 0.9, "count", r"{\an5\pos(360,330)\fs110\c&HFFFFFF&\3c&H000000&\bord6%s\fad(0,200)}起立" % pop, 13)
    E(KIRI + 0.75, KIRI + 1.8, "count", r"{\an5\pos(360,330)\fs110\c&HFFFFFF&\3c&H000000&\bord6%s\fad(0,200)}礼" % pop, 13)
    # エンドカード
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,250)\fs40\c&HDDDDDD&\3c&H000000&\bord4\fad(300,0)}出席番号13番　AFTER STORY", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,345)\fs92\c&HFFFFFF&\3c&H000000&\bord6%s\fad(200,0)}完" % pop, 16)
    E(ENDCARD + 1.0, END, "count", r"{\an5\pos(360,470)\fs50\c&HFFFFFF&\3c&H000000&\bord5\fad(200,0)}どっちのENDが好き？", 17)
    S(ENDCARD + 1.2, END, rect(30, 540, 690, 690), "&H2E9AC8&", "&H00&", 16, r"\fad(150,0)")
    E(ENDCARD + 1.2, END, "count", r"{\an4\pos(140,615)\fs40\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}自分に入れて、帰ったEND", 17)
    S(ENDCARD + 1.4, END, rect(30, 720, 690, 870), "&HC07030&", "&H00&", 16, r"\fad(150,0)")
    E(ENDCARD + 1.4, END, "count", r"{\an4\pos(140,795)\fs40\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}ユイに入れた、このEND", 17)
    E(ENDCARD + 1.7, END, "count", r"{\an5\pos(360,960)\fs50\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで教えて　", 17)
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [ENDCARD])
        if st_ < ENDCARD: E(st_, min(en, nxt), who, r"{\an5\pos(360,1040)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

KIRI = 31.6

def mix(*xs):
    n = max(len(x) for x in xs); out = np.zeros(n)
    for x in xs: out[:len(x)] += x
    return out
def click(sec=0.06, f=3200): return R.lp(R.noise(sec), f) * R.dec(sec, 0.008)
def gunshot():
    return mix(R.hp(R.noise(0.02), 2000) * R.dec(0.02, 0.004) * 1.2, R.lp(R.kick(160, 50, 0.25, 0.05), 1500) * 1.3, R.lp(R.noise(0.6), 2500) * R.dec(0.6, 0.12) * 0.6)
def notif(): return mix(np.sin(2 * np.pi * 1568 * R.tt(0.12)) * R.dec(0.12, 0.05), np.concatenate([np.zeros(R.n_(0.1)), np.sin(2 * np.pi * 2093 * R.tt(0.2)) * R.dec(0.2, 0.07)]))
def chime(t0):
    """ゆがんだ学校のチャイム"""
    for k, f in enumerate((659.3, 523.3, 587.3, 392.0, 392.0, 587.3, 659.3, 523.3)):
        n = R.tt(1.6); w = 1 + 0.004 * np.sin(2 * np.pi * 3 * n) - 0.02 * k / 8
        sig = (np.sin(2 * np.pi * f * w * n) + 0.3 * np.sin(2 * np.pi * f * 2.01 * w * n)) * R.dec(1.6, 0.6)
        add(sig, t0 + k * 0.42, 0.22, 0.3 * (-1) ** k)
def sparkle(sec=1.6):
    rng = np.random.default_rng(3); out = np.zeros(R.n_(sec))
    for k in range(70):
        f = rng.uniform(2500, 7000); d = rng.uniform(0.05, 0.25); o = int(rng.uniform(0, sec - d) * SR)
        g = np.sin(2 * np.pi * f * R.tt(d)) * R.dec(d, d * 0.3) * (1 - o / len(out)); out[o:o + len(g)] += g
    return out
def buzzer(sec=0.7):
    n = R.tt(sec); sq = np.sign(np.sin(2 * np.pi * 110 * n)) * 0.5 + np.sign(np.sin(2 * np.pi * 116.5 * n)) * 0.5
    return R.lp(sq, 2500) * np.minimum(1, (sec - n) / 0.08)
def rip(sec=0.45):
    n = R.tt(sec); env = np.minimum(1, n / 0.03) * R.dec(sec, sec * 0.5)
    x = R.noise(sec) * (0.6 + 0.4 * np.sign(np.sin(2 * np.pi * 38 * n * (1 + 2 * n))))
    return R.bp(x, 900, 6000) * env
def step():
    a = R.lp(R.kick(90, 45, 0.18, 0.04), 700) * 0.8
    b = R.lp(R.noise(0.05), 2500) * R.dec(0.05, 0.01) * 0.4
    a[:len(b)] += b[:len(a)]
    return a
def slide(sec=0.6):
    n = R.tt(sec); return R.bp(R.noise(sec), 200, 1800) * np.sin(np.pi * n / sec) * (1 + 0.3 * np.sin(2 * np.pi * 23 * n))
def glitch_snd(sec=0.35, seed=0):
    """デジタルのバグ音：ガリガリした粗いノイズ＋途切れる矩形波"""
    rng = np.random.default_rng(seed); n = R.n_(sec)
    hold = int(rng.integers(20, 90)); x = np.repeat(rng.uniform(-1, 1, n // hold + 1), hold)[:n]
    f = rng.uniform(180, 900); sq = np.sign(np.sin(2 * np.pi * f * R.tt(sec) * (1 - 0.5 * R.tt(sec) / sec)))
    gate = np.repeat(rng.random(n // 1200 + 1) < 0.6, 1200)[:n]
    return (x * 0.7 + sq * 0.35) * gate * np.minimum(1, (sec - R.tt(sec)) / 0.03)
def bell(sec):
    """火災報知器のベル"""
    n = R.tt(sec); tone = sum(np.sin(2 * np.pi * f * n) * g for f, g in ((1840, 1.0), (2470, 0.6), (3710, 0.35), (5020, 0.2)))
    return tone * (0.55 + 0.45 * np.sign(np.sin(2 * np.pi * 19 * n))) * np.minimum(1, n / 0.05) * np.minimum(1, (sec - n) / 0.2)
def crackle(sec):
    rng = np.random.default_rng(9); base = R.lp(R.noise(sec), 900) * 0.6
    for _ in range(int(sec * 30)):
        o = int(rng.uniform(0, sec - 0.02) * SR); d = R.hp(R.noise(0.012), 1500) * R.dec(0.012, 0.003) * rng.uniform(0.5, 1.6)
        base[o:o + len(d)] += d
    return base
def heart():
    return mix(R.lp(R.kick(55, 38, 0.22, 0.05), 300), np.concatenate([np.zeros(R.n_(0.16)), R.lp(R.kick(50, 35, 0.2, 0.05), 300) * 0.7]))

def shatter(sec=1.6):
    """ガラスが割れる：鋭い破裂＋飛び散る破片の高い音"""
    rng = np.random.default_rng(5); out = np.zeros(R.n_(sec))
    b = R.hp(R.noise(0.08), 1800) * R.dec(0.08, 0.02) * 1.4; out[:len(b)] += b
    for k in range(90):
        f = rng.uniform(2800, 9000); d = rng.uniform(0.02, 0.12); o = int((rng.uniform(0, 0.9) ** 2.2) * (sec - d) * SR)
        g = np.sin(2 * np.pi * f * R.tt(d)) * R.dec(d, d * 0.25) * rng.uniform(0.2, 0.8); out[o:o + len(g)] += g
    return out
def beep(f=1320, sec=0.12): return np.sin(2 * np.pi * f * R.tt(sec)) * np.minimum(1, (sec - R.tt(sec)) / 0.02)
def tick(): return R.bp(R.noise(0.025), 2500, 7000) * R.dec(0.025, 0.006)
def roar(sec=1.8, f0=70.0, seed=0):
    """化け物の咆哮：低いうなり＋ざらついた息＋金属的なきしみ"""
    rg = np.random.default_rng(seed); n = R.n_(sec); tt = R.tt(sec)
    f = f0 * (1 + 0.15 * np.sin(2 * np.pi * 5.5 * tt)) * (1 + 0.3 * tt / sec)
    ph = 2 * np.pi * np.cumsum(f) / SR
    body = np.tanh(3 * (np.sin(ph) + 0.6 * np.sin(2.01 * ph) + 0.4 * np.sin(3.03 * ph)))
    breath = R.bp(rg.uniform(-1, 1, n), 300, 2400) * 1.2
    screech = R.bp(rg.uniform(-1, 1, n), 2500, 5200) * (0.5 + 0.5 * np.sin(2 * np.pi * 17 * tt))
    env = np.minimum(1, tt / 0.08) * np.minimum(1, (sec - tt) / 0.5)
    return (0.8 * body + 0.6 * breath + 0.25 * screech) * env
def flesh(sec=0.5, seed=1):
    """肉が裂ける・骨がきしむ音"""
    rg = np.random.default_rng(seed); n = R.n_(sec); x = np.zeros(n)
    for _ in range(14):
        p = rg.integers(0, n - 400); L = rg.integers(150, 900)
        x[p:p + L] += R.bp(rg.uniform(-1, 1, L), 400, 3000)[:len(x[p:p + L])] * rg.uniform(0.4, 1.0)
    return x + 0.6 * R.lp(rg.uniform(-1, 1, n), 300) * R.dec(sec, sec / 3)
def wood(sec=0.6):
    """机がぶつかって転がる音"""
    return mix(R.lp(R.noise(sec), 1800) * R.dec(sec, 0.06), 0.7 * R.kick(180, 90, sec, 0.05), np.concatenate([np.zeros(R.n_(0.18)), 0.6 * R.lp(R.noise(sec - 0.18), 1500) * R.dec(sec - 0.18, 0.05)]))
def blade_ring(sec=2.0):
    """白い刃が生まれる：澄んだ金属の響き"""
    tt = R.tt(sec); x = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.9 / (1 + k * 0.4))) / (1 + k) for k, f in enumerate([1318.5, 1975.5, 2637.0, 3951.1]))
    return x * np.minimum(1, tt / 0.01)
def burn(sec=3.0):
    """白く燃えて崩れる：ごうっという炎とぱちぱち"""
    return mix(R.lp(R.noise(sec), 900) * np.minimum(1, R.tt(sec) / 0.3) * np.exp(-R.tt(sec) / 1.6), 0.5 * crackle(sec))
def build_sfx():
    B.block_final(add, END, clench=GROW, pillars=BATTLE, swing=ATK1, slash=SLASH[0], catch=FLOWER, swarm=BLADE, domain=CORE, rise=FINAL - 1.5,
                  fhit=FINAL, sun=BURN + 0.6, dawn=YUIBACK + 1.0, title=ENDCARD, tail=0.0)
    # ユイの顔が裂ける
    add(flesh(0.6, 3), SPLIT, 0.7); add(K.hit(1.5), SPLIT, 0.85); add(X.braam(2.4, 27.0), SPLIT + 0.02, 0.6); add(X.tinnitus(1.4, 5600), SPLIT + 0.1, 0.06)
    add(glitch_snd(0.4, 5), SPLIT, 0.4)
    # 化け物に変わる（骨がきしむ）→ 咆哮
    for k in range(7): add(flesh(0.35, 10 + k), GROW + k * 0.25, 0.45)
    add(roar(2.0, 62.0, 1), GROWN - 0.1, 0.9); add(K.hit(1.2), GROWN, 0.5)
    # BATTLE START
    add(K.hit(1.6), BATTLE, 0.8); add(X.braam(2.0, 30.0), BATTLE + 0.02, 0.5); add(X.whip(0.3), BATTLE - 0.25, 0.35)
    # 1撃目：なぎ払い → 机が吹き飛ぶ
    add(X.whip(0.4), ATK1 - 0.2, 0.55); add(K.hit(1.4), ATK1 + 0.15, 0.7)
    for k in range(3): add(wood(0.7), ATK1 + 0.2 + k * 0.14, 0.55)
    add(roar(1.3, 80.0, 2), RULE + 0.1, 0.6)
    # 2撃目：たたきつけ → 吹き飛ばされる
    add(X.whip(0.45), ATK2 - 0.35, 0.5); add(K.boom_big(2.0), ATK2 + 0.05, 0.8); add(wood(0.8), ATK2 + 0.15, 0.5)
    add(X.tinnitus(1.6, 4800), ATK2 + 0.1, 0.06)
    # 菊を手にとる → 刃になる
    add(B.music_box(B.nf("E6"), 1.6), FLOWER + 1.0, 0.12)
    add(X.swell(1.2), BLADE - 1.0, 0.45); add(blade_ring(2.4), BLADE, 0.5); add(K.hit(1.1), BLADE, 0.5)
    # 斬撃
    for k, s_ in enumerate(SLASH):
        add(K.whoosh(0.22), s_ - 0.2, 0.6); add(K.slash(), s_, 0.8); add(K.hit(1.3), s_ + 0.02, 0.6); add(flesh(0.35, 30 + k), s_ + 0.03, 0.5)
    add(roar(1.6, 95.0, 3), SLASH[1] + 0.1, 0.7)
    # 胸が開いて、焼けた時計
    add(flesh(0.8, 50), CORE - 0.4, 0.6); add(K.hit(1.2), CORE, 0.6); add(X.braam(2.4, 26.0), CORE + 0.05, 0.5)
    for k in range(5): add(tick(), CORE + 0.5 + k * 0.5, 0.5)
    # とどめ
    add(K.whoosh(0.3), FINAL - 0.3, 0.7); add(K.hit(2.0), FINAL, 0.9); add(shatter(1.4), FINAL + 0.02, 0.6); add(roar(2.4, 55.0, 4), FINAL + 0.1, 0.75)
    add(bell(3.0), FINAL + 0.3, 0.35)
    add(burn(3.4), FINAL + 0.6, 0.55)
    # 号令（起立・礼）と、さようなら
    add(rip(0.25), KIRI + 0.05, 0.12)
    add(sparkle(2.0), WHITE - 0.2, 0.25)

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(1.2):] *= np.linspace(1, 0, R.n_(1.2))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "gk6_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "gk6_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "gk_ep6.mp4")
    em = []
    for nm, ch in (("self", "🙋"), ("yui", "🎀"), ("down", "👇")):
        pth = os.path.join(HERE, "gk6_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    fc = ("[0:v]vignette=PI/5.5,ass=gk6_ui.ass[v0];"
          "[2:v]scale=110:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=110:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];[4:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=60:y=867:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=60:y=1137:enable='gte(t,%.2f)'[v2];[v2][e3]overlay=x=860:y=1395:enable='gte(t,%.2f)'[v]"
          % (ENDCARD + 1.2, ENDCARD + 1.4, ENDCARD + 1.7, ENDCARD + 1.2, ENDCARD + 1.4, ENDCARD + 1.7))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_GK6_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow", "-maxrate", "12M", "-bufsize", "24M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)

def mon_fx(x):
    """化け物の声：低く重ねて、リングモジュレーションで歪ませる"""
    from scipy.signal import resample
    lo = resample(x, int(len(x) / 0.72))[: len(x)]; lo = np.concatenate([lo, np.zeros(len(x) - len(lo))])
    tt = np.arange(len(x)) / SR
    ring = x * np.sin(2 * np.pi * 52 * tt)
    y = 0.55 * x + 0.9 * lo + 0.5 * ring
    return np.tanh(2.2 * y) * 0.7
def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "mon"]
        _add = R.add
        def add_fx(sig, t, gain=1.0, pan=0.0):
            if any(abs(t - m) < 0.6 for m in mon_t): sig = mon_fx(sig)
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
