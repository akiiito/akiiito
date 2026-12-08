"""
make_reel_kb18.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第18話 本社編「店長、副業禁止です」（株式会社丑三ツ 社長＝この店の店長）
  1) --voice で声（kb18_voice.npy / kb18_lines.json）
  2) create_kb18.py → post_kb6.py --src frames_KB18 --dst frames_KB18_post で絵
  3) 引数なしで 絵＋組織図＋声＋効果音＋BGM＋UI＋字幕 → kb_ep17.mp4（--ui なら音と字幕だけ）
  型：G 共感コメディ（人手不足・連勤の店長に、規則を守らせて休ませる）。制作シートは kb_eps/ep18.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB18 as LINES0
from kb18_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "tencho": (593129376, 593129376, 0.0, 1.0, 0.85),     # 店長（＝丑三ツ 社長）：低くつかれた声（蒼月ハヤテ）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "tencho": (0, 0, 1.1, 0.12)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("本社", "ほんしゃ"), ("事務所", "じむしょ"), ("店長", "てんちょう"), ("異形", "いぎょう"), ("会社", "かいしゃ"), ("深夜", "しんや"), ("来ない", "こない"),
             ("強い", "つよい"), ("お言葉", "おことば"), ("副業禁止", "ふくぎょうきんし"), ("自分", "じぶん"), ("書いた", "かいた"), ("規則", "きそく"),
             ("人手", "ひとで"), ("寝て", "ねて")]
VOICE_NPY = os.path.join(HERE, "kb18_voice.npy"); LINES_JSON = os.path.join(HERE, "kb18_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: tencho,{f},74,&H00B0E8FF,&H00B0E8FF,&H00304060,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_tc(t):
    h = 100.0
    if t >= KINSHI + 0.6: h = 100 - 100 * min(1.0, (t - KINSHI - 0.6) / (JIBUN + 0.6 - KINSHI - 0.6))   # 副業禁止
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
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs50\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (col, name), 13)
    # ---- 冒頭の大見出し
    H1 = TENCHO + 0.9
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 58, "&HF080FF&", "異形の会社の社長の", 0.0, H1, 11, "", 6, "&H400040&")
    T(360, 200, 56, "&HFFFFFF&", "正体が、わかった", 0.0, H1, 11, "", 5)
    NOTE(360, 1200, "※本社は、丑三ツ町1-1（この店）", HONSHA + 0.6, TURN - 0.05, 32)
    SFXT(360, 560, 150, "&H30E0FF&", "クルッ", TURN, 0.6, -6)
    S(TENCHO + 0.2, NAZE - 0.05, rect(150, 1160, 570, 1250), "&H206030&", "&H10&", 14, pop)
    T(360, 1185, 26, "&HB0FFC0&", "株式会社 丑三ツ　社長", TENCHO + 0.2, NAZE - 0.05, 15, pop, 0)
    T(360, 1225, 38, "&HFFFFFF&", "この店の、店長", TENCHO + 0.2, NAZE - 0.05, 15, pop, 3)
    NOTE(360, 1200, "※第15話から、ずっと「不在」", NAZE + 0.3, BAITO - 0.05, 36)
    NOTE(360, 1200, "※深夜バイトの求人、応募0件", BAITO + 0.5, IGYO - 0.05, 34)
    NOTE(360, 1200, "※第17話「長所：深夜に強い」", IGYO + 0.5, OKOTOBA - 0.05, 34)
    move(KINSHI, JIBUN + 0.4, "接客技", "店長、副業禁止です", "&H30D0FF&")
    NOTE(360, 1200, "※掲示カードの署名：店長", JIBUN + 0.4, HITODE - 0.05, 36)
    for k, (txt, dt) in enumerate((("元 営業部長：深夜バイト", 0.5), ("元 経理部長：レジ締め", 0.9), ("元 人事部長：防犯カメラ", 1.3))):
        NOTE(360, 330 + 80 * k, txt, HITODE + dt, NETE - 0.05, 34)
    NOTE(360, 1200, "※店長、本日で200連勤", NETE + 0.4, REISAN - 0.05, 38)
    # ---- 社長（店長）のHP
    t = TENCHO + 0.9; step = 1 / 24; END_HP = JIBUN + 1.2
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_tc(t)
        xa, xb = 200, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(110, 86, 28, "&HFFFFFF&", "社長", TENCHO + 0.9, END_HP, 13, "", 3)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1165, 30, "&H30E0FF&", "がんばりすぎの人に、送ってあげて", TAG + 0.3, END, 16, r"\fad(200,0)", 3)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, door_chime, tick, beep = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.door_chime, K11.tick, K11.beep

def bgm():
    beat = 60 / 84; t = 0.2; k = 0                                   # 冒頭：社長室の重い低音
    while t < TURN:
        add(B.piano(B.nf(["C2", "C2", "D#2", "D2"][k % 4]), 0.5, 0.5), t, 0.08)
        if k % 4 == 0: add(B.pad([B.nf("C2"), B.nf("F#2"), B.nf("C3")], beat * 4, 400), t, 0.08)
        t += beat; k += 1
    beat = 60 / 104; t = TENCHO + 0.2; k = 0                          # 店長の事情：とぼけた電子音
    lead = ["E5", "D5", "C5", "D5", "E5", "G5", "E5", "D5"]
    while t < OKOTOBA - 0.1:
        add(B.chip(B.nf(["C3", "A2", "F2", "G2"][(k // 4) % 4]), 0.2, 0.45), t, 0.07)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.22), t, 0.045)
        t += beat; k += 1
    beat = 60 / 120; t = OKOTOBA; k = 0                               # お言葉ですが：緊張
    while t < KINSHI - 0.1:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.14)
        t += beat; k += 1
    beat = 60 / 76; t = HITODE; k = 0                                 # 人手なら、もういます〜：あたたかいピアノ
    prog = [["F2", "A3", "C4", "E4"], ["G2", "B3", "D4", "G4"], ["E2", "G3", "B3", "E4"], ["A2", "C4", "E4", "A4"]]
    while t < TAG - 0.4:
        ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch[:3]], beat * 4, 500), t, 0.07)
        add(B.piano(B.nf(ch[1 + k % 3]), 0.5, 0.5), t, 0.06)
        t += beat; k += 1

def build_sfx():
    bgm()
    add(K.whoosh(0.3), HONSHA, 0.3)
    add(K.whoosh(0.5), TURN, 0.45); add(bigthud(), TURN + 0.5, 0.45)
    add(K.whoosh(0.3), NAZE, 0.3)
    add(K11.plop(400), BAITO + 0.4, 0.35)
    add(K.whoosh(0.3), OKOTOBA + 0.2, 0.3)
    add(K.whoosh(0.3), KINSHI, 0.4); add(K.hit(1.8), KINSHI + 0.6, 0.5)
    add(K11.plop(300), JIBUN + 0.2, 0.35)
    for k in range(3): add(K11.plop(600 + 150 * k), HITODE + 0.5 + 0.4 * k, 0.3)

def render_mp4():
    R.LINES = [tuple(l) for l in json.load(open(LINES_JSON, encoding="utf-8"))]
    voice = np.load(VOICE_NPY)
    voice = np.concatenate([voice, np.zeros((max(0, R.n_(DUR + TAIL + 1) - len(voice)), 2))])
    R.MIX = np.zeros_like(voice); build_sfx()
    tg = kb_brand.find(R.LINES)
    if tg: R.MIX = kb_brand.tagline(R.MIX, SR, tg[0], tg[1])   # 決め台詞の音の型（シリーズ共通）
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.04):] *= np.linspace(1, 0, R.n_(0.04))[:, None]
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb18_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb18_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep18.mp4")
    src = os.path.join(HERE, "frames_KB18_post" if os.path.isdir(os.path.join(HERE, "frames_KB18_post")) else "frames_KB18", "%04d.png")
    fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb18_ui.ass[v]"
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
