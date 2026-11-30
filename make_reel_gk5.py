"""
make_reel_gk5.py ― 学園デスゲーム『出席番号13番』第5話（最終話）「最後の投票」（「なんで来た」ルート）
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
from gk_lines import GK5 as LINES0
from gk5_timing import *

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
})
R.VOICE.update({"ren": (0, 0, 1.1, 0.04), "ann": (0, 0, 1.0, 0.2), "yui": (0, 0, 1.1, 0.05), "kaito": (0, 0, 1.1, 0.05), "sae": (0, 0, 1.0, 0.06), "mio": (0, 0, 1.1, 0.03), "b2": (0, 0, 1.1, 0.03)})
R.SPK_REF_TEXT[:] = ["今日の放課後、少しだけ話せる", "写真、見せてくれる", "ううん、なんでもない", "また明日ね", "窓の外、きれいだね"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("2年B組", "にねんびーぐみ"), ("準備室", "じゅんびしつ"), ("火事", "かじ"), ("味方", "みかた"), ("13番", "じゅうさんばん"), ("11番", "じゅういちばん"), ("12番", "じゅうにばん"), ("14番", "じゅうよんばん"), ("10秒", "じゅうびょう"), ("透けてる", "すけてる"), ("一緒", "いっしょ"), ("機能", "きのう"), ("削除", "さくじょ"), ("権限", "けんげん"), ("移行", "いこう"), ("異世界", "いせかい"), ("消失", "しょうしつ"), ("登録", "とうろく"), ("1発", "いっぱつ"), ("1票", "いっぴょう"), ("15人", "じゅうごにん"), ("名札", "なふだ"), ("塗りつぶされてる", "ぬりつぶされてる"), ("正解", "せいかい"), ("違反", "いはん"), ("3人", "さんにん"), ("規約違反", "きやくいはん"), ("検知", "けんち"), ("管理者", "かんりしゃ"), ("白石", "しらいし"), ("蓮", "れん"), ("出席簿", "しゅっせきぼ"), ("日直", "にっちょく"), ("一年", "いちねん"), ("委員長", "いいんちょう"), ("黒い枠", "くろいわく"), ("席", "せき"), ("出ろ", "でろ"), ("出口", "でぐち"), ("出られない", "でられない"), ("戻ってる", "もどってる"), ("戻る", "もどる"), ("死んでた", "しんでた"), ("動かない", "うごかない"), ("仕組んだ", "しくんだ"), ("最後", "さいご"), ("放送", "ほうそう"), ("選んで", "えらんで"), ("残る", "のこる"), ("来た", "きた"), ("帰れる", "かえれる"), ("気づけたら", "きづけたら")]
VOICE_NPY = os.path.join(HERE, "gk5_voice.npy"); LINES_JSON = os.path.join(HERE, "gk5_lines.json")


STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: ren,{f},68,&H00FFFFFF,&H00FFFFFF,&H00202020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: yui,{f},68,&H00E8D0FF,&H00E8D0FF,&H00502040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kaito,{f},68,&H00FFE0B0,&H00FFE0B0,&H00402010,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: mio,{f},64,&H00C0E0FF,&H00C0E0FF,&H00203040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: b2,{f},70,&H00B0C8FF,&H00B0C8FF,&H00102040,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: sae,{f},66,&H00D0FFD8,&H00D0FFD8,&H00204020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: ann,{f},60,&H00FFE8A0,&H00FFE8A0,&H00402000,&H00000000,-1,0,0,0,100,100,1,0,1,7,0,5,16,16,0,1\n"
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
    # 前回の選択
    E(0.0, CRACK, "card", r"{\an8\pos(360,64)\fs26\c&HDDDDDD&\3c&H000000&\bord3}前回、あなたは{\c&H3030FF&}「なんで来た」{\c&HDDDDDD&}を選んだ", 10)
    # 画面が割れる → BAD STORY
    S(CRACK, CRACK + 0.08, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H20&", 14)
    band(CRACK, 2.85, 380, 560)
    E(CRACK, 2.85, "count", r"{\an5\pos(360,470)\fs120\c&H1818E0&\3c&HFFFFFF&\bord6\frz4%s\fad(0,200)}BAD STORY" % big, 13)
    # 放送の声は――ユイ
    E(PA, SPKW + 0.5, "hud", r"{\an5\pos(360,330)\fs34\c&HFFE8A0&\3c&H000000&\bord3}♪ ピンポンパンポーン", 12)
    band(REVEAL, 5.6, 170, 420)
    E(REVEAL, 5.6, "count", r"{\an5\pos(360,230)\fs46\c&HFFFFFF&\3c&H000000&\bord5\fad(0,200)}放送の声は――", 12)
    E(REVEAL + 0.45, 5.6, "count", r"{\an5\pos(360,345)\fs130\c&H2020F0&\3c&HFFFFFF&\bord7\frz-5%s\fad(0,200)}ユイ" % big, 13)
    # タイトル
    E(5.6, 9.2, "card", r"{\an8\pos(360,64)\fs28\c&HDDDDDD&\3c&H000000&\bord3\fad(200,300)}出席番号13番　{\c&HFFFFFF&\fs40}最終話「最後の投票」", 10)
    # 消えたんじゃない、帰っただけ
    band(HALL + 0.3, HALLEND, 170, 400)
    E(HALL + 0.3, HALLEND, "count", r"{\an5\pos(360,235)\fs50\c&HFFFFFF&\3c&H000000&\bord5\fad(100,200)}消えたんじゃない。", 12)
    E(HALL + 1.1, HALLEND, "count", r"{\an5\pos(360,335)\fs56\c&H40C8FF&\3c&H000000&\bord5%s\fad(0,200)}泣きながら、帰っただけ" % pop, 13)
    # ユイがこっちに残ろうとする
    gl(OFFER + 0.9, CLKGO, 360, 280, 52, "ユイが、こちら側に来ようとしている", 12, r"\fad(80,100)")
    # 時計が動き出す
    circle(CLKGO + 0.2, VOTE, CLKXY[0], CLKXY[1], 150)
    gl(CLKGO + 0.25, CLKGO + 1.15, 360, CLKXY[1] + 230, 110, "16:44", 12)
    gl(CLKGO + 1.15, VOTE, 360, CLKXY[1] + 230, 110, "16:45", 12, pop)
    E(CLKGO + 1.2, VOTE, "count", r"{\an5\pos(360,250)\fs44\c&HFFFFFF&\3c&H000000&\bord5\fad(100,0)}止まっていた時間が、{\c&H3030FF&}動き出した", 12)
    # 投票用紙
    S(VOTE, CARD, rect(60, 110, 660, 400), "&HF2F2F2&", "&H00&", 12, r"\fad(120,0)\move(0,-320,0,0,0,220)")
    S(VOTE, CARD, rect(60, 110, 660, 170), "&H3A3AA8&", "&H00&", 13, r"\fad(120,0)\move(0,-320,0,0,0,220)")
    E(VOTE, CARD, "card", r"{\an5\pos(360,140)\fs34\c&HFFFFFF&\fad(120,0)\move(360,-180,360,140,0,220)}投　票　用　紙", 14)
    E(VOTE, CARD, "card", r"{\an5\pos(360,215)\fs34\c&H202020&\fad(120,0)\move(360,-105,360,215,0,220)}いないはずの生徒は？", 14)
    S(VOTE, CARD, rect(110, 260, 610, 370), "&HFFFFFF&", "&H00&", 13, r"\fad(120,0)\move(0,-320,0,0,0,220)")
    E(VOTE + 0.5, CARD, "card", r"{\an4\pos(130,315)\fs52\c&H202020&\t(0,500,\alpha&HFF&)\t(500,1000,\alpha&H00&)\t(1000,1500,\alpha&HFF&)\t(1500,2000,\alpha&H00&)\t(2000,2500,\alpha&HFF&)\t(2500,3000,\alpha&H00&)\t(3000,3500,\alpha&HFF&)\t(3500,4000,\alpha&H00&)}｜", 15)
    # カウントダウン 10 → 3（止まる）
    for k, n in enumerate(range(10, 2, -1)):
        a_, b_ = COUNTS[k], (COUNTS[k + 1] if k + 1 < len(COUNTS) else CARD)
        col = "&HFFFFFF&" if n > 7 else "&H2020F0&"
        E(a_, b_, "count", r"{\an5\pos(585,540)\fs%d\c%s\3c&H000000&\bord6\fscx150\fscy150\t(0,120,\fscx100\fscy100)}%d" % (210 if n > 7 else 250, col, n), 18 if n == 3 else 13)
    # 止まった「3」はカードの上へ移す（選択肢に重ねない）
    E(CARD, END, "count", r"{\an5\pos(360,175)\fs190\c&H2020F0&\3c&H000000&\bord6\move(585,540,360,175,0,200)}3", 18)
    # 2択カード
    S(CARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H50&", 15, r"\fad(250,0)")
    E(CARD, END, "count", r"{\an5\pos(360,330)\fs64\c&HFFFFFF&\3c&H000000&\bord6\fad(200,0)}最後の1票。\N誰に入れる？", 16)
    S(CARD + 0.15, END, rect(30, 430, 690, 600), "&H2E9AC8&", "&H00&", 16, r"\fad(150,0)\t(0,120,\fscx102\fscy102)")
    E(CARD + 0.15, END, "count", r"{\an4\pos(140,515)\fs46\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}自分（13番 白石 蓮）", 17)
    E(CARD + 0.35, END, "count", r"{\an5\pos(360,650)\fs44\c&H40E0FF&\3c&H000000&\bord4\fad(150,0)}それとも", 17)
    S(CARD + 0.5, END, rect(30, 700, 690, 870), "&HC07030&", "&H00&", 16, r"\fad(150,0)\t(0,120,\fscx102\fscy102)")
    E(CARD + 0.5, END, "count", r"{\an4\pos(140,785)\fs48\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}ユイ", 17)
    E(CARD + 0.8, END, "count", r"{\an5\pos(360,960)\fs50\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで教えて　", 17)
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [CARD])            # 次のセリフが出たら前のは消す
        sty = "yuipa" if (who == "ann" and st_ < 6) else who                # 冒頭の放送はユイの口から
        if st_ < CARD: E(st_, min(en, nxt), sty, r"{\an5\pos(360,1040)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

CLKXY = (360, 640)      # 時計（画面上の位置）
COUNTS = [COUNT0 + sum(0.95 * 0.9 ** j for j in range(k)) for k in range(8)]   # 10..3 の出る時刻（だんだん速く）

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
def build_sfx():
    B.deathgame_bgm(add, END, ghosts=(HALL, HALL + 0.5, HALL + 1.0, HALL + 1.5, HALL + 2.0, HALL + 2.5), climax=OFFER, win_=99.0, alarm=CARD, final=(COUNT0, END), tail=0.0)
    # 叫ぶ → 画面が割れる
    add(X.whip(0.3), 0.0, 0.35); add(K.hit(1.0), 0.05, 0.4)
    add(shatter(), CRACK, 0.75); add(K.hit(1.5), CRACK, 0.8); add(X.braam(2.4, 27.0), CRACK + 0.02, 0.55); add(X.tinnitus(1.6, 5600), CRACK + 0.1, 0.07)
    add(glitch_snd(0.25, 3), COLD, 0.35)
    # 放送のチャイム → 声がユイの口から
    chime(PA - 0.5)
    add(X.whip(0.25), SPKW - 0.05, 0.3); add(X.whip(0.25), SPKW + 0.45, 0.3)
    add(K.hit(1.4), REVEAL, 0.75); add(X.braam(2.4, 29.0), REVEAL + 0.02, 0.5); add(glitch_snd(0.45, 7), REVEAL, 0.45)
    add(K.hit(1.2), REVEAL + 0.45, 0.6)
    for k in range(6): add(glitch_snd(0.08, 20 + k), 6.0 + k * 0.75 + (k % 2) * 0.3, 0.12)
    # 扉の向こう：泣きながら帰っていく
    add(X.whip(0.35), HALL - 0.1, 0.35); add(K.hit(0.9), HALL + 0.2, 0.35)
    for k, f in enumerate(([220.0, 261.6, 329.6], [174.6, 220.0, 261.6], [196.0, 246.9, 293.7])):
        for j, fq in enumerate(f): add(B.piano(fq, 2.0, 0.6), HALL + 0.2 + k * 1.1 + j * 0.06, 0.16)
    for t_ in np.arange(HALL + 0.1, HALLEND, 0.42): add(step(), t_, 0.12)
    add(X.whip(0.3), HALLEND - 0.1, 0.3)
    # ユイがこっちに来ようとする
    add(X.swell(1.0), OFFER - 0.9, 0.4); add(K.hit(1.2), OFFER + 0.9, 0.55); add(X.braam(2.4, 28.0), OFFER + 0.92, 0.45)
    for k in range(10): add(glitch_snd(0.1, 40 + k), OFFER + 0.9 + k * 0.2, 0.15 + 0.02 * k)
    # 時計が動き出す
    add(X.whip(0.3), CLKGO - 0.1, 0.35); add(K.hit(1.3), CLKGO + 0.2, 0.6)
    for k in range(8):
        add(tick(), CLKGO + 0.25 + k * 0.5, 0.55 if k % 2 == 0 else 0.4)
    add(K.hit(1.1), CLKGO + 1.15, 0.5); add(X.tinnitus(1.2, 4600), CLKGO + 1.2, 0.05)
    # 投票用紙
    add(rip(0.3), VOTE, 0.25); add(X.whip(0.3), VOTE - 0.05, 0.3)
    # カウントダウン：ビープ＋心臓（だんだん速く）
    for k, t_ in enumerate(COUNTS):
        add(beep(1320 if k < 5 else 1760), t_, 0.3); add(heart(), t_ + 0.02, 0.5 + 0.03 * k)
    add(K.hit(1.4), CARD, 0.6); add(glitch_snd(0.5, 90), CARD, 0.4); add(X.braam(2.4, 30.0), CARD + 0.05, 0.35)

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(1.2):] *= np.linspace(1, 0, R.n_(1.2))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "gk5_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "gk5_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "gk_ep5.mp4")
    em = []
    for nm, ch in (("self", "🙋"), ("yui", "🎀"), ("down", "👇")):
        pth = os.path.join(HERE, "gk5_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    fc = ("[0:v]vignette=PI/5.5,ass=gk5_ui.ass[v0];"
          "[2:v]scale=110:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=110:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];[4:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];"
          "[v0][e1]overlay=x=60:y=718:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=60:y=1123:enable='gte(t,%.2f)'[v2];[v2][e3]overlay=x=860:y=1395:enable='gte(t,%.2f)'[v]"
          % (CARD + 0.15, CARD + 0.5, CARD + 0.8, CARD + 0.15, CARD + 0.5, CARD + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_GK5_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow", "-maxrate", "12M", "-bufsize", "24M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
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
