"""
make_reel_kb24.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第24話「30名様、ご来店」（幽霊のなかま）
  1) --voice で声（kb24_voice.npy / kb24_lines.json）
  2) create_kb24.py → post_kb6.py --src frames_KB24 --dst frames_KB24_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep24.mp4（--ui なら音と字幕だけ）
  型：A 格闘（30人の幽霊の群れ）。感情の柱 L0。§19 C1（次の客のシルエット）＋F1・F2・F3・F5。冒頭10秒で第23話の予告と隠れ異常を回収。制作シートは kb_eps/ep24.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB24 as LINES0
from kb24_timing import *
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
    "mure": (YUREI_VOICE, YUREI_VOICE, -0.06, 0.85, 0.6),    # 30人のうらめしや（あとで重ねて群れの声にする）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "yurei": (0, 0, 1.1, 0.3), "mure": (0, 0, 1.1, 0.35)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("最後尾", "さいこうび")]
R.VV_READ += [("深夜", "しんや"), ("今夜", "こんや"), ("見えて", "みえて"), ("店員", "てんいん"), ("停電", "ていでん"), ("手", "て"),
             ("来た", "きた"), ("来ます", "きます"), ("最後尾", "さいこうび"), ("並んだ", "ならんだ"), ("名様", "めいさま"), ("多い", "おおい")]
VOICE_NPY = os.path.join(HERE, "kb24_voice.npy"); LINES_JSON = os.path.join(HERE, "kb24_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: yurei,{f},70,&H00FFE8D8,&H00FFE8D8,&H00603030,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: mure,{f},76,&H00FFD8C8,&H00FFD8C8,&H00502020,&H00000000,-1,1,0,0,100,100,1,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：幽霊30名 × レイ（絶対事項：毎話バトル）
HUD0 = URA - 0.9; FIGHT = URA - 0.3; HUD_END = TAG - 0.6
STING = OOI + 0.7          # 「1人、多い」→ またたき（シンの後ろに、髪で顔の見えない女）
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_mure(t):
    return 100 - 30 * ramp(t, SAIKO + 1.2, 0.3) - 30 * ramp(t, CHA + 0.9, 0.3) - 30 * ramp(t, KO - 0.7, 0.3) - 10 * ramp(t, KO - 0.25, 0.25)
def hp_rei(t):
    return 100 - 30 * ramp(t, URA + 1.2, 0.3) - 35 * ramp(t, GURU + 0.6, 0.3)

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
    # ---- 冒頭：見出し（第23話の予告の回収）
    A0 = NAKAMA + 0.5
    S(0.0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, A0, 11, "", 5)
    T(360, 200, 56, "&HFFD0A0&", "幽霊が、なかまを連れて来た", 0.0, A0, 11, "", 6, "&H402010&")
    NOTE(360, 1200, "※ドアは、開いていません", 0.4, NAKAMA - 0.05, 36)
    # ---- 前回の隠れ異常の答え（見つけた人：なし）
    A1 = HUD0 - 0.05
    S(A0, A1, rect(30, 60, 690, 330), "&H000000&", "&H28&", 14, pop)
    T(360, 108, 34, "&H30E0FF&", "前回の「おかしな所」の答え", A0, A1, 15, pop, 3)
    T(360, 172, 50, "&HFFFFFF&", "たなの上の、小さい幽霊", ANS - 0.1, A1, 15, pop, 5)
    T(360, 240, 40, "&HFFD0A0&", "見つけた人：なし", ANS + 0.4, A1, 15, pop, 4)
    T(360, 296, 28, "&HC0C0C0&", "次からは、当てた人を動画で紹介します", ANS + 0.8, A1, 15, r"\fad(150,0)", 2)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_mure, HUD0, HUD_END, "&HFFD0A0&")
    T(112, 86, 26, "&HFFD0A0&", "幽霊×30", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "なかまを連れた客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(URA, MIMI - 0.05, "幽霊の技（30名で）", "うらめしや×30")
    flash(URA + 1.2, "&HFFC0C0&"); dmg(470, 200, "-30", URA + 1.2)
    emove(GURU, SAIKO - 0.05, "幽霊の技", "ぐるぐる")
    flash(GURU + 0.6, "&HFFE0E0&"); dmg(470, 200, "-35", GURU + 0.6)
    T(360, 660, 90, "&H3030FF&", "PINCH", GURU + 1.0, SAIKO - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    T(360, 700, 96, "&H30E0FF&", "COUNTER", SAIKO + 0.1, SAIKO + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(SAIKO, NARA - 0.05, "接客技⑧", "最後尾のご案内", "&HFFC060&")
    flash(SAIKO + 1.2); dmg(430, 130, "-30", SAIKO + 1.2, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "1 HIT", SAIKO + 1.2, CHA + 0.9, 17, pop + r"\i1", 5)
    NOTE(360, 1200, "※30名様、一列になりました", NARA + 0.1, CHA - 0.05, 36)
    move(CHA, KO - 0.05, "接客技⑨", "お一人様、お茶1本まで", "&HFFC060&")
    flash(CHA + 0.9); dmg(430, 130, "-30", CHA + 0.9, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "2 HIT", CHA + 0.9, KO - 0.7, 17, pop + r"\i1", 5)
    flash(KO - 0.7); dmg(430, 130, "-30", KO - 0.7, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "3 HIT", KO - 0.7, KO + 1.0, 17, pop + r"\i1", 5)
    flash(KO - 0.25)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※全員、お茶を持って帰りました", KO + 0.3, MATA - 0.05, 34)
    NOTE(360, 1200, "※お会計：お茶 31本", KAZU + 0.3, OOI - 0.05, 38)
    # ---- §19 C1＋F1：次の客のシルエット（決め台詞のあと）
    S(NEXT, END, rect(40, 200, 680, 470), "&H000000&", "&H30&", 14, pop)
    T(360, 255, 44, "&HFFD0A0&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 330, 60, "&HFFFFFF&", "次の客は、だれ？", NEXT + 0.2, END, 15, pop, 5)
    T(360, 405, 34, "&H30E0FF&", "ヒント：きゅうりを買いに来る", NEXT + 0.6, END, 15, r"\fad(150,0)", 3)
    T(360, 448, 24, "&HC0C0C0&", "当てた人は、次の話で紹介します", NEXT + 0.9, END, 15, r"\fad(150,0)", 2)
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
    beat = 60 / 156; t = FIGHT; k = 0                                  # バトル：速い電子音
    bass = ["C3", "C3", "G#2", "A#2"]
    while t < SAIKO:
        add(B.chip(B.nf(bass[(k // 2) % 4]), 0.14, 0.45), t, 0.05)
        if k % 2 == 0: add(R.lp(R.kick(120, 50, 0.2, 0.06), 1200), t, 0.13)
        t += beat; k += 1
    beat = 60 / 132; t = SAIKO + 0.9; k = 0                            # 一列に並ぶ〜帰っていく：きっちりした行進
    while t < KO - 0.3:
        add(B.chip(B.nf(["C4", "G4", "E4", "G4"][k % 4]), 0.08, 0.3), t, 0.035)
        if k % 2 == 0: add(B.chip(B.nf(["C3", "G2"][(k // 2) % 2]), 0.12, 0.45), t, 0.045)
        t += beat; k += 1
    beat = 60 / 66; t = KO + 0.8; k = 0                                # K.O.〜31本：またドローン（こわい方へ）
    while t < TAG - 0.8:
        if k % 4 == 0: add(B.pad([B.nf("C2"), B.nf("C#2"), B.nf("G2")], beat * 4, 300), t, 0.05)
        if t < OOI: add(B.music_box(B.nf(["C5", "D#5", "G4", "F#4"][k % 4]), 0.8), t, 0.025)
        t += beat; k += 1

def build_sfx():
    bgm()
    for i in range(6): add(ghost_whoosh(1.0 + 0.1 * i), IKKI + 0.25 * i, 0.28)   # 何人も、ドアをすりぬけてくる
    add(wind(1.6), 0.1, 0.2)
    add(B.music_box(B.nf("C6"), 1.0), ANS + 0.1, 0.05)                # 答え：たなの上
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(K.hit(1.0), URA + 1.2, 0.4)
    for i in range(5): add(ghost_whoosh(0.7), GURU + 0.2 * i, 0.25)      # ぐるぐる
    add(K.hit(1.2), GURU + 0.6, 0.35)
    add(K.whoosh(0.25), SAIKO + 0.1, 0.35)
    for i in range(6): add(K11.plop(500 + 60 * i), SAIKO + 0.6 + 0.08 * i, 0.18)   # ぴたっと並ぶ
    add(K.hit(1.2), SAIKO + 1.2, 0.35)
    add(K.hit(1.2), CHA + 0.9, 0.35); add(K.hit(1.4), KO - 0.7, 0.35)
    add(K.hit(2.0), KO - 0.25, 0.45); add(bigthud(), KO, 0.4); add(K11.ko_bell(), KO, 0.3)
    for i in range(4): add(ghost_whoosh(0.9), KO + 0.4 + 0.3 * i, 0.2)   # 一人ずつ帰っていく
    add(ghost_whoosh(1.2), MATA + 1.3, 0.35)
    add(buzz_off(0.6), STING - 0.1, 0.5); add(bigthud(), STING, 0.25)   # またたき（1人、多い）

def chorus(voice):
    """「うらめしや」を、ずらして重ねる＝30人の声"""
    for st_, en, *_rest in R.LINES:
        if _rest[-1] != "mure": continue
        a, b = R.n_(st_), R.n_(en + 0.3); seg = voice[a:b].copy()
        rng = np.random.RandomState(24)
        for i in range(7):
            f = 0.88 + 0.035 * i; d = R.n_(0.04 + 0.05 * i)
            idx = np.arange(0, len(seg) - 1, f); sh = np.stack([np.interp(idx, np.arange(len(seg)), seg[:, c]) for c in range(2)], 1)
            pan = rng.uniform(-0.6, 0.6); sh[:, 0] *= 1 - pan * 0.5; sh[:, 1] *= 1 + pan * 0.5
            e = min(len(voice), a + d + len(sh)); voice[a + d:e] += sh[:e - a - d] * 0.32
    return voice

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    last_end = max(l[1] for l in R.LINES)
    assert len(voice) >= R.n_(last_end + 0.1), "声のファイルが短い（%.2f秒 < 最後の台詞 %.2f秒）：--voice で作り直す" % (len(voice) / SR, last_end)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    voice = chorus(voice)
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    # 決め台詞のあとの音は、共通の処理で消されないよう後から足す（第19話の反省）
    add(K11.pinpon() * 0.5, NEXT + 0.1, 0.3); add(wind(1.5), NEXT, 0.2)   # 予告：ドアの外の小さな影
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb24_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb24_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep24.mp4")
    src = os.path.join(HERE, "frames_KB24_post" if os.path.isdir(os.path.join(HERE, "frames_KB24_post")) else "frames_KB24", "%04d.png")
    # 「1人、多い」：蛍光灯がまたたく（暗く・青く）。絵では、またたきの間だけシンの後ろに女が立つ
    dk = "between(t,%.3f,%.3f)*(1-mod(floor(t*12),2))" % (STING - 0.1, STING + 0.75)
    fc = ("[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];"
          "[b]curves=all='0/0 0.5/0.07 1/0.62':enable='%s',colorbalance=bs=0.25:bm=0.15:enable='%s'[d];[d]ass=kb24_ui.ass[v]" % (dk, dk))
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
