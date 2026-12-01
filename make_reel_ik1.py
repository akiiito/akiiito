"""
make_reel_ik1.py ― 『異形狩り ―影ナシ―』第1話「影のない生徒」
  1) --voice で声（ik1_voice.npy / ik1_lines.json）
  2) create_ik1.py → post_ik1.py で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋字幕 → ik_ep1.mp4（--ui なら音と字幕だけ）
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_gk6 as G6
from ik_lines import IK1 as LINES0
from ik1_timing import *

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "nagi": (1325133120, 1325133120, -0.04, 1.0, 0.85),   # ナギ（主観・異形狩り）：低めで落ち着いた声
    "aoi": (1717361472, 1717361472, 0.02, 1.05, 1.2),     # アオイ（クラスメイト）
    "mon": (888753760, 888753760, -0.12, 0.85, 0.6),      # 異形（ミサキの声が低く歪む）
})
R.VOICE.update({"nagi": (0, 0, 1.1, 0.04), "aoi": (0, 0, 1.1, 0.05), "mon": (0, 0, 1.3, 0.35)})
R.SPK_REF_TEXT[:] = ["今日の放課後、少しだけ話せる", "写真、見せてくれる", "ううん、なんでもない", "また明日ね", "窓の外、きれいだね"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("一体", "いったい"), ("人間", "にんげん"), ("影", "かげ"), ("一緒", "いっしょ"), ("仲間", "なかま")]
VOICE_NPY = os.path.join(HERE, "ik1_voice.npy"); LINES_JSON = os.path.join(HERE, "ik1_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: nagi,{f},68,&H00FFF0D8,&H00FFF0D8,&H00402810,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: aoi,{f},66,&H00D8F0FF,&H00D8F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: mon,{f},72,&H00F040C0,&H00F040C0,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,16,16,0,1\n"
    "Style: card,{f},44,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,1,0,1,0,0,5,20,20,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# 画面上の位置（720x1280）：create_ik1 のテスト画で確かめた値
ANS_CIRCLE = (470, 905, 120)      # 3秒クイズ：影がない子の足もと
FEET_CIRCLE = (360, 900, 190)     # 自分の足もと
REPLAY_CIRCLE = (470, 1010, 150)  # 冒頭：机の上の手（影がない）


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
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&HFF30C0&\3c&HFF30C0&\bord0\alpha&H60&%s}%s" % (x - 7, y + 2, fs, extra, text), layer)
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&H30FFFF&\3c&H30FFFF&\bord0\alpha&H60&%s}%s" % (x + 7, y - 2, fs, extra, text), layer)
        E(t0, t1, "count", r"{\an5\pos(%d,%d)\fs%d\c&HFFFFFF&\3c&H000000&\bord5%s}%s" % (x, y, fs, extra, text), layer + 1)
    def slash_arc(t0, a):
        if a == 0: d = "m 620 260 b 520 520 330 760 90 900 l 120 860 b 330 720 500 500 600 250"
        elif a == 1: d = "m 100 300 b 260 560 470 780 650 940 l 610 960 b 440 800 240 580 80 320"
        else: d = "m 660 420 b 480 520 280 640 60 700 l 80 660 b 290 600 470 490 640 400"
        S(t0, t0 + 0.2, d, "&HFFFFFF&", "&H00&", 14, r"\blur2\fad(0,120)")
        S(t0, t0 + 0.2, d, "&HFFD080&", "&H40&", 13, r"\blur9\fad(0,120)")
    # ---- 0〜2秒：フック
    band(0.0, QUIZ, 150, 330)
    E(0.05, QUIZ, "count", r"{\an5\pos(360,205)\fs56\c&HFFFFFF&\3c&H000000&\bord5%s}この中に1体" % big, 13)
    E(0.25, QUIZ, "count", r"{\an5\pos(360,285)\fs80\c&H3030FF&\3c&HFFFFFF&\bord6%s}異形がいる" % big, 13)
    # ---- 3秒クイズ
    band(QUIZ, ANSWER, 120, 300)
    E(QUIZ, ANSWER, "count", r"{\an5\pos(360,170)\fs50\c&HFFFFFF&\3c&H000000&\bord5%s}3秒で見つけて" % pop, 13)
    for k in range(3):
        E(QUIZ + 0.3 + k, QUIZ + 1.25 + k, "count", r"{\an5\pos(360,255)\fs110\c&H30E0FF&\3c&H000000&\bord7%s}%d" % (big, 3 - k), 13)
    E(QUIZ + 0.3, ANSWER, "card", r"{\an8\pos(360,330)\fs26\c&HDDDDDD&\3c&H000000&\bord3\fad(150,0)}（止めて探してもOK）", 12)
    # ---- 正解：影がない
    S(ANSWER, ANSWER + 0.07, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H40&", 14)
    circle(ANSWER + 0.1, TURN, *ANS_CIRCLE)
    E(ANSWER + 0.1, TURN, "count", r"{\an5\pos(%d,%d)\fs50\c&H3030FF&\3c&HFFFFFF&\bord5%s}影がない" % (ANS_CIRCLE[0], ANS_CIRCLE[1] - ANS_CIRCLE[2] - 45, pop), 13)
    band(ANSWER + 0.5, TURN + 0.6, 140, 320)
    E(ANSWER + 0.5, TURN + 0.6, "count", r"{\an5\pos(360,185)\fs34\c&H30E0FF&\3c&H000000&\bord4%s\fad(0,200)}異形狩りのルール" % pop, 13)
    E(ANSWER + 0.75, TURN + 0.6, "count", r"{\an5\pos(360,262)\fs62\c&HFFFFFF&\3c&H000000&\bord6%s\fad(0,200)}異形には、影がない" % pop, 13)
    # ---- 首が回る → 異形
    gl(TURN + 0.2, GROWN, 360, 560, 56, "ミツカッチャッタ", 12, r"\fad(60,100)")
    # ---- BATTLE START
    S(BATTLE, BATTLE + 0.07, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H30&", 14)
    band(BATTLE, BATTLE + 1.5, 400, 600)
    E(BATTLE, BATTLE + 1.5, "count", r"{\an5\pos(360,470)\fs104\c&HFF60C0&\3c&H101010&\bord8\frz5%s\fad(0,200)}BATTLE" % big, 13)
    E(BATTLE + 0.15, BATTLE + 1.5, "count", r"{\an5\pos(360,560)\fs70\c&HFFFFFF&\3c&H101010&\bord7%s\fad(0,200)}START" % big, 13)
    E(BATTLE + 0.9, NAKAMA, "card", r"{\an8\pos(360,58)\fs40\c&HFFFFFF&\3c&H000000&\bord4\fad(200,300)}異形狩り {\c&HFF60C0&}―影ナシ―{\c&HDDDDDD&\fs28}　第1話", 10)
    for k, s_ in enumerate(SLASH):
        slash_arc(s_ - 0.02, k % 3)
        E(s_, s_ + 0.45, "count", r"{\an5\pos(%d,%d)\fs120\c&HFFFFFF&\3c&H101010&\bord7\frz%d%s\fad(0,150)}斬" % ((520, 300, 470, 330)[k], (330, 420, 300, 380)[k], (-10, 8, -6, 6)[k], big), 14)
        E(s_ + 0.05, s_ + 0.9, "count", r"{\an6\pos(690,620)\fs64\c&H30E0FF&\3c&H000000&\bord5%s\fad(0,200)}%d{\fs36}HIT" % (pop, k + 1), 14)
    # ---- 盗んだ影
    E(CORE + 0.4, FINAL - 0.1, "count", r"{\an5\pos(360,250)\fs44\c&HFFFFFF&\3c&H000000&\bord5%s\fad(100,200)}胸の中に――盗んだ「影」" % pop, 13)
    # ---- 撃破
    S(FINAL, FINAL + 0.1, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H00&", 14)
    E(FINAL + 0.1, BURN + 1.6, "count", r"{\an5\pos(360,330)\fs140\c&HFFFFFF&\3c&H8020A0&\bord8\frz-4%s\fad(0,250)}撃破" % big, 13)
    # ---- どんでん返し
    circle(LOOKDOWN + 0.4, VEIN + 0.3, *FEET_CIRCLE)
    E(LOOKDOWN + 0.4, VEIN + 0.3, "count", r"{\an5\pos(%d,%d)\fs64\c&H3030FF&\3c&HFFFFFF&\bord6%s}影がない" % (FEET_CIRCLE[0], FEET_CIRCLE[1] - FEET_CIRCLE[2] - 55, pop), 13)
    gl(VEIN + 0.7, BLACK, 360, 330, 52, "ダカラ、ナカマ、ッテ", 12, r"\fad(100,100)")
    # ---- 暗転：教訓
    S(BLACK, REPLAY, rect(0, 0, 720, 1280), "&H000000&", "&H00&", 15, r"\fad(150,100)")
    E(BLACK + 0.2, REPLAY, "count", r"{\an5\pos(360,560)\fs46\c&HFFFFFF&\3c&H000000&\bord3\fad(250,100)}異形は、", 16)
    E(BLACK + 0.6, REPLAY, "count", r"{\an5\pos(360,660)\fs54\c&H3030FF&\3c&H000000&\bord3\fad(250,100)}自分が異形だと気づかない。", 16)
    # ---- 冒頭のリプレイ
    S(REPLAY, REPLAY + 0.06, rect(0, 0, 720, 1280), "&HFFFFFF&", "&H30&", 14)
    band(REPLAY, ENDCARD, 140, 320)
    E(REPLAY, ENDCARD, "count", r"{\an5\pos(360,190)\fs40\c&HFFFFFF&\3c&H000000&\bord4%s}最初の3秒、もう一回見て" % pop, 13)
    E(REPLAY + 0.2, ENDCARD, "count", r"{\an7\pos(30,350)\fs34\c&H3030FF&\3c&HFFFFFF&\bord3}● REPLAY  0:01", 13)
    circle(REPLAY + 0.6, ENDCARD, *REPLAY_CIRCLE)
    E(REPLAY + 0.8, ENDCARD, "count", r"{\an5\pos(360,268)\fs44\c&H30E0FF&\3c&H000000&\bord5%s}手の下に、影がない" % pop, 13)
    # ---- エンドカード
    S(ENDCARD, END, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 15, r"\fad(400,0)")
    E(ENDCARD + 0.2, END, "count", r"{\an5\pos(360,230)\fs44\c&HFFFFFF&\3c&H000000&\bord4\fad(300,0)}異形狩り {\c&HFF60C0&}―影ナシ―", 16)
    E(ENDCARD + 0.5, END, "count", r"{\an5\pos(360,330)\fs58\c&HFFFFFF&\3c&H000000&\bord5%s\fad(200,0)}何回目で気づいた？" % pop, 16)
    for k, (txt, col) in enumerate((("1回目で気づいた", "&H2E9AC8&"), ("2回目で気づいた", "&HC07030&"), ("気づかなかった", "&H5030A0&"))):
        y0 = 420 + k * 150
        S(ENDCARD + 1.0 + 0.2 * k, END, rect(30, y0, 690, y0 + 120), col, "&H00&", 16, r"\fad(150,0)")
        E(ENDCARD + 1.0 + 0.2 * k, END, "count", r"{\an4\pos(150,%d)\fs44\c&HFFFFFF&\3c&H303030&\bord4\fad(150,0)}%s" % (y0 + 60, txt), 17)
    E(ENDCARD + 1.8, END, "count", r"{\an5\pos(360,920)\fs48\c&HFFFFFF&\3c&H000000&\bord5\fad(150,0)}コメントで教えて", 17)
    E(ENDCARD + 2.3, END, "count", r"{\an5\pos(360,1010)\fs32\c&HDDDDDD&\3c&H000000&\bord3\fad(200,0)}次回　第2話「狩られる側」", 17)
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [BLACK])
        if st_ < BLACK: E(st_, min(en, nxt), who, r"{\an5\pos(360,1080)\fad(60,100)}%s" % text, 9)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")


def unsheathe(sec=1.2):
    """抜刀：鞘をすべる金属音 → 澄んだ響き"""
    tt = R.tt(sec); scrape = R.bp(R.noise(0.35), 2500, 9000) * np.minimum(1, R.tt(0.35) / 0.25) * 0.6
    ring_ = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.7 / (1 + k * 0.5))) / (1 + k) for k, f in enumerate([1760.0, 2637.0, 3520.0, 5274.0]))
    out = ring_ * 0.8; out[:len(scrape)] += scrape
    return out
def twist(sec=0.9, seed=4):
    """首が回る：ごきごきと骨が鳴る"""
    rg = np.random.default_rng(seed); out = np.zeros(R.n_(sec))
    for k in range(9):
        o = int(rg.uniform(0, sec - 0.06) * SR); c = R.bp(R.noise(0.05), 600, 4000) * R.dec(0.05, 0.01) * rg.uniform(0.6, 1.2)
        out[o:o + len(c)] += c
    return out + 0.4 * G6.flesh(sec, seed)
def smoke(sec=3.0):
    """黒い煙になって崩れる：低いうねり＋ざらざら"""
    tt = R.tt(sec)
    return G6.mix(R.lp(R.noise(sec), 500) * np.minimum(1, tt / 0.2) * np.exp(-tt / 1.4), 0.4 * R.bp(R.noise(sec), 1500, 5000) * np.exp(-tt / 0.6))
def build_sfx():
    B.block_final(add, END, clench=GROW, pillars=BATTLE, swing=ATK1, slash=SLASH[0], catch=NAKAMA, swarm=ATK2, domain=CORE, rise=FINAL - 1.5,
                  fhit=FINAL, sun=BURN + 0.6, dawn=QUIET, title=ENDCARD, tail=0.0)
    # 0秒：抜刀の音（フック）
    add(unsheathe(1.0), 0.0, 0.55); add(K.hit(1.2), 0.02, 0.5); add(X.braam(2.2, 30.0), 0.05, 0.4)
    # 3秒クイズ：時計の音
    for k in range(3):
        add(G6.tick(), QUIZ + 0.3 + k, 0.7); add(G6.beep(880, 0.1), QUIZ + 0.3 + k, 0.25)
    add(G6.heart(), QUIZ + 0.8, 0.5); add(G6.heart(), QUIZ + 1.8, 0.55); add(G6.heart(), QUIZ + 2.8, 0.6)
    # 正解
    add(K.hit(1.4), ANSWER, 0.7); add(X.braam(2.4, 27.0), ANSWER + 0.02, 0.5); add(G6.rip(0.3), ANSWER + 0.1, 0.25)
    # 首が回る
    add(twist(1.0, 4), TURN, 0.8); add(G6.glitch_snd(0.4, 7), TURN + 0.2, 0.35); add(X.tinnitus(1.4, 5600), TURN + 0.1, 0.05)
    # 異形になる
    for k in range(7): add(G6.flesh(0.35, 10 + k), GROW + k * 0.22, 0.45)
    add(G6.roar(2.0, 70.0, 1), GROWN - 0.1, 0.9); add(K.hit(1.2), GROWN, 0.5)
    # BATTLE START・抜刀
    add(K.hit(1.6), BATTLE, 0.8); add(X.braam(2.0, 30.0), BATTLE + 0.02, 0.5); add(unsheathe(1.4), BLADE - 0.1, 0.6)
    # なぎ払い → 机が飛ぶ
    add(X.whip(0.4), ATK1 - 0.2, 0.55); add(K.hit(1.4), ATK1 + 0.15, 0.7)
    for k in range(3): add(G6.wood(0.7), ATK1 + 0.2 + k * 0.14, 0.55)
    # たたきつけ
    add(X.whip(0.45), ATK2 - 0.35, 0.5); add(K.boom_big(2.0), ATK2 + 0.05, 0.8); add(G6.wood(0.8), ATK2 + 0.15, 0.5)
    # 斬撃
    for k, s_ in enumerate(SLASH):
        add(K.whoosh(0.22), s_ - 0.2, 0.6); add(K.slash(), s_, 0.8); add(K.hit(1.3), s_ + 0.02, 0.6); add(G6.flesh(0.35, 30 + k), s_ + 0.03, 0.5)
    add(G6.roar(1.6, 95.0, 3), SLASH[1] + 0.1, 0.7)
    # 胸が開く
    add(G6.flesh(0.8, 50), CORE - 0.4, 0.6); add(K.hit(1.2), CORE, 0.6); add(X.braam(2.4, 26.0), CORE + 0.05, 0.5)
    # とどめ → 黒い煙
    add(K.whoosh(0.3), FINAL - 0.3, 0.7); add(K.hit(2.0), FINAL, 0.9); add(G6.shatter(1.4), FINAL + 0.02, 0.5); add(G6.roar(2.4, 55.0, 4), FINAL + 0.1, 0.75)
    add(smoke(3.2), FINAL + 0.5, 0.6)
    # どんでん返し
    add(G6.heart(), STARE + 1.0, 0.5); add(G6.heart(), STARE + 2.0, 0.55)
    add(K.hit(1.6), LOOKDOWN + 0.35, 0.8); add(X.braam(2.6, 25.0), LOOKDOWN + 0.37, 0.6); add(X.tinnitus(2.0, 5200), LOOKDOWN + 0.4, 0.06)
    for k in range(4): add(G6.heart(), LOOKDOWN + 1.0 + k * 0.6, 0.6 + 0.1 * k)
    add(twist(1.2, 9), VEIN, 0.6); add(G6.flesh(0.8, 60), VEIN + 0.6, 0.5); add(G6.glitch_snd(0.5, 11), VEIN + 0.7, 0.3)
    add(K.boom_big(2.4), BLACK, 0.6)
    # リプレイ：巻き戻し
    add(G6.glitch_snd(0.5, 13), REPLAY - 0.3, 0.4); add(unsheathe(1.0), REPLAY + 0.05, 0.35)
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
    wav = os.path.join(HERE, "ik1_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "ik1_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "ik_ep1.mp4")
    em = []
    for nm, ch in (("one", "😎"), ("two", "😳"), ("none", "😱"), ("down", "👇")):
        pth = os.path.join(HERE, "ik1_%s.png" % nm); em.append(pth)
        subprocess.run(["python3", "-c", "import s2_endcard as e; e.emoji_png(%r, %r, 160)" % (ch, pth)], check=True, cwd=HERE)
    T0 = ENDCARD + 1.0
    fc = ("[0:v]vignette=PI/5.5,ass=ik1_ui.ass[v0];"
          "[2:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e1];[3:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e2];"
          "[4:v]scale=100:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e3];[5:v]scale=90:-1,format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[e4];"
          "[v0][e1]overlay=x=80:y=%d:enable='gte(t,%.2f)'[v1];[v1][e2]overlay=x=80:y=%d:enable='gte(t,%.2f)'[v2];"
          "[v2][e3]overlay=x=80:y=%d:enable='gte(t,%.2f)'[v3];[v3][e4]overlay=x=870:y=1665:enable='gte(t,%.2f)'[v]"
          % (T0, T0 + 0.2, T0 + 0.4, T0 + 0.8, 3 * (420 + 60) // 2 - 50 + 20, T0, 3 * (570 + 60) // 2 - 50 + 20, T0 + 0.2, 3 * (720 + 60) // 2 - 50 + 20, T0 + 0.4, T0 + 0.8))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", os.path.join(HERE, "frames_IK1_post", "%04d.png"), "-i", wav,
                    "-loop", "1", "-i", em[0], "-loop", "1", "-i", em[1], "-loop", "1", "-i", em[2], "-loop", "1", "-i", em[3],
                    "-filter_complex", fc, "-map", "[v]", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "slow", "-maxrate", "12M", "-bufsize", "24M",
                    "-af", "loudnorm=I=-14:TP=-1.0:LRA=11", "-c:a", "aac", "-b:a", "192k", "-ar", str(SR), "-t", "%.3f" % (DUR + TAIL),
                    "-movflags", "+faststart", mp4], check=True, cwd=HERE)
    print("wrote", mp4)


def main():
    if "--voice" in sys.argv:
        mon_t = [l[0] for l in R.LINES if l[5] == "mon"]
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
