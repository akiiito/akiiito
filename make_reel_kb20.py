"""
make_reel_kb20.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第20話「当店に、終電はございません」（きさらぎ駅の駅員）
  1) --voice で声（kb20_voice.npy / kb20_lines.json）
  2) create_kb20.py → post_kb6.py --src frames_KB20 --dst frames_KB20_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep20.mp4（--ui なら音と字幕だけ）
  型：A 格闘。§19 C1（次の客の正体当て）＋F1/F2。制作シートは kb_eps/ep20.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB20 as LINES0
from kb20_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "eki": (1310138977, 1310138977, -0.04, 1.0, 0.9),       # 駅員：阿井田 茂（Calm）＝落ち着いた構内放送の声
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "eki": (0, 0, 1.0, 0.05)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("駅", "えき"), ("終電", "しゅうでん"), ("ご案内", "ごあんない"), ("お乗り", "おのり"), ("お客様", "おきゃくさま"),
             ("当店", "とうてん"), ("帰れ", "かえれ"), ("始発", "しはつ"), ("助かった", "たすかった")]
VOICE_NPY = os.path.join(HERE, "kb20_voice.npy"); LINES_JSON = os.path.join(HERE, "kb20_lines.json")
TEL_END = SHU                                             # これより前の駅員の声は電話ごし

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: eki,{f},70,&H00FFE0B0,&H00FFE0B0,&H00503010,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：駅員 × レイ
HUD_END = TAG - 0.6
def hp_eki(t):
    h = 100.0
    if t >= SHUDEN + 0.9: h = 100 - 60 * min(1.0, (t - SHUDEN - 0.9) / 0.5)          # 接客技①：当店に、終電はございません
    if t >= SHIHATSU + 0.9: h = 40 - 40 * min(1.0, (t - SHIHATSU - 0.9) / (KO - SHIHATSU - 0.9))   # 接客技②：始発まで、こちらで
    return h
def hp_rei(t):
    h = 100.0
    if t >= NORI + 0.8: h = 100 - 30 * min(1.0, (t - NORI - 0.8) / 0.3)            # 敵の技：乗車案内
    if t >= BOKU + 0.2: h = 70 - 25 * min(1.0, (t - BOKU - 0.2) / 0.3)             # 敵の技：発車ベル（シンを引っぱる）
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
        E(t0, t1, "count", r"{\an6\move(1020,545,690,545,0,120)\fs%d\c&H60D0FF&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(560 / max(1, len(name)))), name), 13)
    def flash(t0, col="&HFFFFFF&"):
        S(t0, t0 + 0.25, rect(0, 0, 720, 1280), col, "&H60&", 19, r"\fad(0,220)")
    def dmg(x, y, txt, t0, col="&H3030FF&"):
        T(x, y, 54, col, txt, t0, t0 + 0.8, 18, r"\move(%d,%d,%d,%d,0,800)\t(500,800,\alpha&HFF&)" % (x, y, x, y - 60), 5)
    # ---- 冒頭：着信カード＋見出し（第19話の引きの回収）
    H1 = SHU + 0.2
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, H1, 11, "", 5)
    T(360, 200, 56, "&H60D0FF&", "きさらぎ駅から電話", 0.0, H1, 11, "", 6, "&H003050&")
    SFXT(560, 420, 90, "&H30E0FF&", "プルルル", 0.0, 0.5, 8)
    NOTE(360, 1200, "※第19話の、次の電話", ANNAI + 0.6, SHU - 0.05, 36)
    SFXT(360, 600, 120, "&HFFFFFF&", "プシュー", DOOR, 0.8, -6)
    NOTE(360, 1200, "※店の外が、駅になりました", DOOR + 0.5, NORI - 0.05, 36)
    # ---- 接客バトル
    def bar(x0, x1, y0, y1, hpf, t0, t1, col):
        t = t0; step = 1 / 24
        while t < t1:
            u = t + step; hk = max(0.0, hpf(t)); low = hk <= 30
            S(t, u, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
            S(t, u, para(x0, y0, x0 + (x1 - x0) * hk / 100, y1), ("&H3030F0&" if int(t * 6) % 2 else "&H2020C0&") if low else col, "&H00&", 12)
            t = u
    HUD0 = NORI
    bar(210, 700, 70, 102, hp_eki, HUD0, HUD_END, "&H30E070&")
    T(112, 86, 26, "&HFFE0B0&", "駅員", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "きさらぎ駅", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(NORI + 0.6, BOKU - 0.1, "駅員の技", "乗車案内：お乗りください")
    flash(NORI + 0.8); dmg(600, 200, "-30", NORI + 0.8)
    emove(BOKU + 0.05, OKYAKU - 0.1, "駅員の技", "発車ベル")
    flash(BOKU + 0.2, "&H4040FF&"); dmg(600, 200, "-25", BOKU + 0.2)
    T(360, 700, 96, "&H30E0FF&", "COUNTER", OKYAKU + 0.1, OKYAKU + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(SHUDEN, KAERE - 0.1, "接客技①", "当店に、終電はございません", "&HFFC060&")
    flash(SHUDEN + 0.9); dmg(560, 130, "-60", SHUDEN + 0.9, "&H30E0FF&")
    T(600, 260, 44, "&H30E0FF&", "1 HIT", SHUDEN + 0.9, SHIHATSU, 17, pop + r"\i1", 5)
    NOTE(360, 1200, "※24時間営業：終電がない", SHUDEN + 1.4, KAERE - 0.05, 36)
    NOTE(360, 1200, "※きさらぎ駅にも、終電のあと電車は来ません", KAERE + 0.5, SHIHATSU - 0.05, 30)
    move(SHIHATSU, KO - 0.05, "接客技②", "始発まで、ホットコーヒー", "&HFFC060&")
    T(600, 260, 44, "&H30E0FF&", "2 HIT", SHIHATSU + 0.9, KO + 1.0, 17, pop + r"\i1", 5)
    flash(KO - 0.25)
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※駅員、温まりました", KO + 0.5, TASU - 0.05, 38)
    # ---- 次の客（§19 C1：正体は第21話で）
    S(NEXT, END, rect(60, 230, 660, 450), "&H000000&", "&H30&", 14, pop)
    T(360, 300, 64, "&HFFFFFF&", "次の客は、だれ？", NEXT, END, 15, pop, 5)
    T(360, 390, 46, "&H3030FF&", "ヒント：時速100km", NEXT + 0.35, END, 15, pop, 4, "&HFFFFFF&")
    T(360, 1165, 32, "&H30E0FF&", "答えは、次の話で", NEXT + 0.6, END, 16, r"\fad(200,0)", 3)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        if abs(st_ - SHUDEN) < 0.01:
            continue   # 接客技①の帯が同じ台詞を出す。下の字幕は「24時間営業」カードの文字を隠すので出さない
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        E(st_, min(en, nxt, NEXT if st_ >= TAG - 0.01 else END), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud = K11.tone, K11.sweep, K11.bigthud

def ring(sec=1.2):
    """日本の電話の呼び出し音（プルルル）"""
    tt = R.tt(sec); sw = (np.sin(2 * np.pi * 16 * tt) > 0)
    y = np.where(sw, np.sin(2 * np.pi * 1300 * tt), np.sin(2 * np.pi * 1550 * tt)) * 0.35
    return y * np.minimum(1, np.minimum(tt / 0.01, (sec - tt) / 0.03))
def hasshabell(sec=1.4):
    """発車ベル（ジリリリ）"""
    tt = R.tt(sec); y = np.sign(np.sin(2 * np.pi * 22 * tt)) * np.sin(2 * np.pi * 2300 * tt) * 0.3 + np.sin(2 * np.pi * 3100 * tt) * 0.1
    return y * np.minimum(1, np.minimum(tt / 0.02, (sec - tt) / 0.05))
def pshu(): return R.bp(R.noise(0.7), 800, 6000) * np.exp(-R.tt(0.7) / 0.25) * 0.8                # 電車のドア（プシュー）
def melody():
    """発車メロディ（短いオルゴール風）"""
    out = np.zeros(R.n_(2.0)); notes = ["E5", "G#5", "B5", "E6", "B5", "G#5"]
    for k, n in enumerate(notes):
        s = B.music_box(B.nf(n), 0.6); a = R.n_(0.22 * k); out[a:a + len(s)] += s[: len(out) - a] if s.ndim == 1 else s[: len(out) - a, 0]
    return out
def footsteps(sec, rate=9.0):
    """ものすごく速い足音（次の客）"""
    out = np.zeros(R.n_(sec)); k = 0.0
    while k < sec - 0.05:
        s = R.lp(R.kick(220, 120, 0.05, 0.015), 2000) * 0.6; a = R.n_(k); out[a:a + len(s)] += s[: len(out) - a]
        k += 1 / rate
    return out

def bgm():
    t = 0.0; k = 0                                                     # 冒頭〜入口：低いうなり＋遠い踏切のような音
    while t < NORI:
        if k % 8 == 0: add(B.pad([B.nf("D2"), B.nf("A2"), B.nf("D#3")], 4.0, 350), t, 0.08)
        add(B.music_box(B.nf(["D5", "F5", "A5", "G#5"][k % 4]) * 0.98, 1.2), t, 0.035)
        t += 0.6; k += 1
    beat = 60 / 120; t = FIGHT; k = 0                                  # 接客バトル：速い電子音＋ドラム
    lead = ["A4", "C5", "E5", "C5", "D5", "F5", "E5", "C5"]
    while t < KAERE - 0.2:
        add(B.chip(B.nf(["A2", "F2", "G2", "E2"][(k // 4) % 4]), 0.18, 0.45), t, 0.06)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.14, 0.22), t, 0.04)
        add(R.lp(R.kick(110, 45, 0.25, 0.07), 1200), t, 0.2)
        t += beat; k += 1
    beat = 60 / 76; t = KAERE + 0.3; k = 0                             # 帰れないんです〜：あたたかいピアノ
    prog = [["F2", "A3", "C4", "E4"], ["G2", "B3", "D4", "G4"], ["E2", "G3", "B3", "E4"], ["A2", "C4", "E4", "A4"]]
    while t < TAG - 1.3:
        ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch[:3]], beat * 4, 500), t, 0.07)
        add(B.piano(B.nf(ch[1 + k % 3]), 0.5, 0.5), t, 0.06)
        t += beat; k += 1
    add(B.piano(B.nf("C4"), 1.2, 0.5), t, 0.06); add(B.piano(B.nf("A2"), 1.2, 0.5), t, 0.05)   # 途中で切らずに終える

def build_sfx():
    bgm()
    add(ring(0.5), 0.0, 0.5)
    add(K.whoosh(0.3), SHU, 0.3)
    add(pshu(), DOOR, 0.5); add(melody(), DOOR + 0.3, 0.35)
    add(K.whoosh(0.3), NORI, 0.3)
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(K.hit(1.0), NORI + 0.8, 0.4)
    add(hasshabell(1.0), BOKU, 0.35); add(K.hit(1.2), BOKU + 0.2, 0.4)
    add(K.whoosh(0.25), OKYAKU + 0.05, 0.35); add(K.hit(1.0), OKYAKU + 0.15, 0.35)
    add(K.whoosh(0.3), SHUDEN, 0.4); add(K.hit(1.8), SHUDEN + 0.9, 0.5)
    add(K11.plop(400), KAERE + 0.3, 0.3)
    add(K.whoosh(0.3), SHIHATSU, 0.35); add(K11.plop(700), SHIHATSU + 0.9, 0.3)
    add(K.hit(2.0), KO - 0.25, 0.5); add(bigthud(), KO, 0.45); add(K11.ko_bell(), KO, 0.35)

def telephone(voice):
    """TEL_END までの駅員の声を、電話ごしの音にする"""
    for st, en, _t, _s, _st, who in R.LINES:
        if who != "eki" or st >= TEL_END: continue
        a, b = R.n_(st - 0.05), min(len(voice), R.n_(en + 0.3))
        for ch in range(voice.shape[1]):
            seg = R.bp(voice[a:b, ch].copy(), 350, 3200)
            voice[a:b, ch] = np.tanh(seg * 2.2) / 2.2 * 1.6
    return voice

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = telephone(np.load(VOICE_NPY))
    last_end = max(l[1] for l in R.LINES)
    assert len(voice) >= R.n_(last_end + 0.1), "声のファイルが短い（%.2f秒 < 最後の台詞 %.2f秒）：--voice で作り直す" % (len(voice) / SR, last_end)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    # 決め台詞のあとの音は、共通の処理で消されないよう後から足す（第19話の反省）
    add(pshu() * 0.6, NEXT, 0.4); add(K.whoosh(0.5), NEXT + 0.3, 0.45); add(footsteps(END - NEXT - 0.4), NEXT + 0.3, 0.4)
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb20_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb20_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep20.mp4")
    src = os.path.join(HERE, "frames_KB20_post" if os.path.isdir(os.path.join(HERE, "frames_KB20_post")) else "frames_KB20", "%04d.png")
    fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb20_ui.ass[v]"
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
