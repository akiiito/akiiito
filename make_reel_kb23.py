"""
make_reel_kb23.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第23話「この店、こわすぎる」（幽霊・逆視点）
  1) --voice で声（kb23_voice.npy / kb23_lines.json）
  2) create_kb23.py → post_kb6.py --src frames_KB23 --dst frames_KB23_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep23.mp4（--ui なら音と字幕だけ）
  型：D 逆視点（幽霊の心の声で進む）。§19 C3（隠れ異常）＋F3・F4・F5。絶対事項のバトルUIあり。制作シートは kb_eps/ep23.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB23 as LINES0
from kb23_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
YUREI_VOICE = int(os.environ.get("YUREI_VOICE", "376644064"))       # 桜音（未使用の声）＝幽霊の女の人
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "yurei": (YUREI_VOICE, YUREI_VOICE, -0.04, 0.9, 0.8),     # 幽霊（声に出す台詞）：低く、ゆっくり
    "kokoro": (YUREI_VOICE, YUREI_VOICE, 0.0, 1.2, 1.0),     # 幽霊の心の声：ふつうの女の子
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "yurei": (0, 0, 1.1, 0.3), "kokoro": (0, 0, 1.1, 0.12)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("深夜", "しんや"), ("今夜", "こんや"), ("見えて", "みえて"), ("店員", "てんいん"), ("停電", "ていでん"), ("手", "て"),
             ("冷たい", "つめたい"), ("温め", "あたため"), ("成仏", "じょうぶつ"), ("来ます", "きます"), ("来ないで", "こないで"), ("越し", "こし")]
VOICE_NPY = os.path.join(HERE, "kb23_voice.npy"); LINES_JSON = os.path.join(HERE, "kb23_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: yurei,{f},70,&H00FFE8D8,&H00FFE8D8,&H00603030,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: kokoro,{f},66,&H00FFD0A0,&H00FFD0A0,&H00402010,&H00000000,-1,1,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：幽霊 × レイ（絶対事項：毎話バトル）。この話は幽霊の側から見る（逆視点）
FIGHT = MIE + 0.9; HUD0 = MIE - 0.1; HUD_END = TAG - 0.6
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_yurei(t):
    return 100 - 30 * ramp(t, ONI + 0.8, 0.3) - 30 * ramp(t, ATA + 0.6, 0.3) - 30 * ramp(t, ATTA + 0.5, 0.3) - 10 * ramp(t, KO - 0.25, 0.25)
def hp_rei(t):
    return 100 - 30 * ramp(t, TEIDEN + 0.3, 0.3) - 35 * ramp(t, TSUME + 0.4, 0.3)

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
    def SFXT(x, y, fs, col, txt, t0, dur=0.7, rot=-8, oc="&H000000&"):
        fs = min(fs, int(620 / max(1, len(txt))))
        T(x, y, fs, col, txt, t0, t0 + dur, 18, r"\frz%d\fscx230\fscy230\t(0,90,\fscx100\fscy100)\t(%d,%d,\alpha&HFF&)\i1" % (rot, int(dur * 1000) - 150, int(dur * 1000)), 8, oc)
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def move(t0, t1, small, name, col):
        S(t0, t1, para(0, 300, 620, 410, 30), "&H000000&", "&H40&", 12, r"\move(-620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs%d\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(640 / max(1, len(name)))), col, name), 13)
    def emove(t0, t1, small, name):
        S(t0, t1, para(100, 470, 720, 580, 30), "&H302000&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,495,690,495,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an6\move(1020,545,690,545,0,120)\fs%d\c&HFFE0A0&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(560 / max(1, len(name)))), name), 13)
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
    # ---- 冒頭：見出し（幽霊の側から見る）
    S(0.0, HUD0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, HUD0, 11, "", 5)
    T(360, 200, 56, "&HFFD0A0&", "幽霊から見た、この店", 0.0, HUD0, 11, "", 6, "&H402010&")
    NOTE(360, 1200, "※ドアは、開いていません", IRA + 0.3, MIE - 0.05, 36)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_yurei, HUD0, HUD_END, "&HFFD0A0&")
    T(112, 86, 26, "&HFFD0A0&", "幽霊", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "おどかしたい客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(URA, ONI - 0.05, "幽霊の技", "うらめしや")
    T(470, 200, 70, "&HC0C0C0&", "MISS", URA + 1.5, URA + 2.2, 18, pop + r"\i1", 5)
    move(ONI, KOWA - 0.05, "接客技⑥", "裏・飯屋のご案内", "&HFFC060&")
    flash(ONI + 0.8); dmg(430, 130, "-30", ONI + 0.8, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "1 HIT", ONI + 0.8, ATA + 0.6, 17, pop + r"\i1", 5)
    NOTE(360, 1200, "※「裏・飯屋」と聞こえました", ONI + 0.5, KOWA - 0.05, 34)
    emove(TEIDEN, TSUME - 0.05, "幽霊の技", "停電")
    flash(TEIDEN + 0.3, "&H000000&"); dmg(470, 200, "-30", TEIDEN + 0.3)
    NOTE(360, 1200, "※レイは、暗くてもレジが打てます", TEIDEN + 0.8, TSUME - 0.05, 32)
    emove(TSUME, OTE - 0.05, "幽霊の技", "つめたい手")
    flash(TSUME + 0.4, "&HFFC080&"); dmg(470, 200, "-35", TSUME + 0.4)
    T(360, 660, 90, "&H3030FF&", "PINCH", TSUME + 0.8, OTE - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    T(360, 700, 96, "&H30E0FF&", "COUNTER", OTE + 0.1, OTE + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(ATA, ATTA - 0.05, "接客技⑦", "温めますか（お客様を）", "&HFFC060&")
    flash(ATA + 0.6); dmg(430, 130, "-30", ATA + 0.6, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "2 HIT", ATA + 0.6, ATTA + 0.5, 17, pop + r"\i1", 5)
    flash(ATTA + 0.5); dmg(430, 130, "-30", ATTA + 0.5, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "3 HIT", ATTA + 0.5, KO + 1.0, 17, pop + r"\i1", 5)
    T(600, 320, 34, "&HFFE0A0&", "（あったかいお茶）", ATTA + 0.6, KO, 17, pop, 3)
    flash(KO - 0.25)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※成仏しかけました", KO + 0.3, JOBU + 1.6, 40)
    NOTE(360, 1200, "※お会計：お茶 1本", MATA + 0.2, KONAI - 0.05, 38)
    # ---- §19 C3：隠れ異常（答えは次の話＝F2）
    S(HINT, YOKOKU, rect(40, 250, 680, 420), "&H000000&", "&H30&", 14, pop)
    T(360, 310, 50, "&HFFFFFF&", "1つだけ、おかしな所がある", HINT, YOKOKU, 15, pop, 5)
    T(360, 380, 32, "&H30E0FF&", "どこか、わかりますか？", HINT + 0.3, YOKOKU, 15, r"\fad(150,0)", 3)
    # ---- §19 F1：次の客の予告（閉まったドアの外に、幽霊がずらり）
    S(YOKOKU, END, rect(40, 220, 680, 470), "&H000000&", "&H30&", 14, pop)
    T(360, 280, 44, "&HFFD0A0&", "次の夜――", YOKOKU, END, 15, pop, 4)
    T(360, 350, 54, "&HFFFFFF&", "幽霊が、なかまを連れて来る", YOKOKU + 0.2, END, 15, pop, 5)
    T(360, 432, 32, "&H30E0FF&", "おかしな所の答えも、次の話で", YOKOKU + 0.6, END, 15, r"\fad(150,0)", 3)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud = K11.tone, K11.sweep, K11.bigthud
def wind(sec):
    tt = R.tt(sec); env = 0.6 + 0.4 * np.sin(2 * np.pi * 3 * tt) ** 2
    return R.bp(R.noise(sec), 300, 2500) * env * np.minimum(1, np.minimum(tt / 0.1, (sec - tt) / 0.2)) * 0.5
def ghost_whoosh(sec=1.0):
    """ひゅ〜どろどろ（すりぬけ）"""
    tt = R.tt(sec); f = 900 - 500 * tt / sec
    return np.sin(2 * np.pi * np.cumsum(f) / SR) * np.sin(np.pi * tt / sec) * 0.25 + R.bp(R.noise(sec), 400, 1800) * np.sin(np.pi * tt / sec) * 0.3
def buzz_off(sec=0.6):
    """蛍光灯が消える（ジジッ → ぷつん）"""
    tt = R.tt(sec); y = np.sign(np.sin(2 * np.pi * 120 * tt)) * 0.15 * (np.random.rand(len(tt)) > 0.4)
    y[int(len(y) * 0.8):] = 0; return y
def bgm():
    beat = 60 / 66; t = 0.0; k = 0                                     # 冒頭：ひゅ〜どろどろ（低いドローン＋オルゴール）
    while t < FIGHT - 0.1:
        if k % 4 == 0: add(B.pad([B.nf("C2"), B.nf("G2"), B.nf("C#3")], beat * 4, 400), t, 0.05)
        add(B.music_box(B.nf(["C5", "D#5", "G4", "F#4"][k % 4]), 0.8), t, 0.03)
        t += beat; k += 1
    beat = 60 / 150; t = FIGHT; k = 0                                  # バトル：速い電子音（停電で止まる）
    bass = ["C3", "C3", "G#2", "A#2"]
    while t < TEIDEN:
        add(B.chip(B.nf(bass[(k // 2) % 4]), 0.14, 0.45), t, 0.05)
        if k % 2 == 0: add(R.lp(R.kick(120, 50, 0.2, 0.06), 1200), t, 0.13)
        t += beat; k += 1
    t = TSUME; k = 0                                                   # 暗やみ：低いドローンだけ
    add(B.pad([B.nf("C2"), B.nf("C#2"), B.nf("G2")], ATA - TSUME, 300), TEIDEN + 0.4, 0.06)
    beat = 60 / 84; t = ATA + 0.2; k = 0                               # 温めますか〜K.O.：やさしいピアノ
    prog = [["F2", "A3", "C4", "F4"], ["C3", "G3", "C4", "E4"], ["D2", "A3", "D4", "F4"], ["A#2", "F3", "A#3", "D4"]]
    while t < KO - 0.3:
        ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch[:3]], beat * 4, 500), t, 0.06)
        add(B.music_box(B.nf(ch[1 + k % 3]) * 2, 0.6), t, 0.04)
        t += beat; k += 1
    beat = 60 / 120; t = JOBU; k = 0                                   # 成仏しかけ〜：とぼけた電子音
    while t < TAG - 1.0:
        add(B.chip(B.nf(["C4", "E4", "G4", "E4"][k % 4]), 0.1, 0.3), t, 0.035)
        if k % 2 == 0: add(B.chip(B.nf("C3"), 0.12, 0.45), t, 0.04)
        t += beat; k += 1
    add(B.music_box(B.nf("F5"), 1.2), t, 0.05); add(B.piano(B.nf("F2"), 1.2, 0.5), t, 0.05)

def build_sfx():
    bgm()
    add(ghost_whoosh(1.4), 0.0, 0.5)                                   # ドアをすりぬける（チャイムは鳴らない）
    add(wind(1.2), 0.1, 0.2)
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(ghost_whoosh(1.6), URA, 0.35)
    add(K.whoosh(0.25), ONI, 0.35); add(K.hit(1.0), ONI + 0.8, 0.4)
    add(buzz_off(0.6), TEIDEN, 0.5); add(K.hit(1.0), TEIDEN + 0.3, 0.3)
    add(ghost_whoosh(0.8), TSUME, 0.3); add(K.hit(1.2), TSUME + 0.4, 0.35)
    add(K.whoosh(0.25), OTE + 0.1, 0.35)
    add(buzz_off(0.3), ATA + 0.4, 0.3); add(K.hit(1.2), ATA + 0.6, 0.35)   # 電気がもどる
    add(K11.plop(600), ATTA - 0.3, 0.3); add(K.hit(1.2), ATTA + 0.5, 0.35)
    add(K.hit(2.0), KO - 0.25, 0.45); add(bigthud(), KO, 0.4); add(K11.ko_bell(), KO, 0.3)
    add(B.music_box(B.nf("C6"), 1.4), KO + 0.3, 0.05); add(B.music_box(B.nf("G6"), 1.4), KO + 0.6, 0.04)   # 成仏しかける（キラキラ）
    add(ghost_whoosh(1.2), MATA + 1.4, 0.4)                            # ドアをすりぬけて帰る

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
    add(K11.tick() if hasattr(K11, "tick") else K.hit(0.3), HINT, 0.4)      # 最後：隠れ異常の問い
    add(K11.pinpon() * 0.5, YOKOKU + 0.1, 0.3); add(ghost_whoosh(1.6), YOKOKU, 0.3)   # 予告：閉まったドアの前で、チャイム
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb23_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb23_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep23.mp4")
    src = os.path.join(HERE, "frames_KB23_post" if os.path.isdir(os.path.join(HERE, "frames_KB23_post")) else "frames_KB23", "%04d.png")
    # 停電（幽霊の技②）：画面を暗く・青くする。消える前と、もどる前は、またたく。白い幽霊だけが明るく残る
    dk = ("between(t,%.3f,%.3f)+between(t,%.3f,%.3f)*mod(floor(t*14),2)+between(t,%.3f,%.3f)*mod(floor(t*14),2)"
          % (TEIDEN + 0.35, ATA + 0.1, TEIDEN, TEIDEN + 0.35, ATA + 0.1, ATA + 0.4))
    fc = ("[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];"
          "[b]curves=all='0/0 0.5/0.07 1/0.62':enable='%s',colorbalance=bs=0.25:bm=0.15:enable='%s'[d];[d]ass=kb23_ui.ass[v]" % (dk, dk))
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
