"""
make_reel_kb16.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第16話「1円、合いません」（株式会社丑三ツ 経理部長・鬼頭）
  1) --voice で声（kb16_voice.npy / kb16_lines.json）
  2) create_kb16.py → post_kb6.py --src frames_KB16 --dst frames_KB16_post で絵
  3) 引数なしで 絵＋組織図＋声＋効果音＋BGM＋UI＋字幕 → kb_ep16.mp4（--ui なら音と字幕だけ）
  型：C 接客一本（立て替え・領収書・数えさせる）。最後に丑三ツの組織図（経理部長：計算中／次は人事部長／社長の正体は？）。制作シートは kb_eps/ep16.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB16 as LINES0
from kb16_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "bucho": (1143949696, 1143949696, -0.04, 0.95, 0.9),    # 元 営業部長・宵闇（宗周定昌）：いまは深夜バイト
    "keiri": (1310138979, 1310138979, -0.05, 0.92, 0.8),    # 丑三ツ 経理部長（阿井田 茂 Heavy）：低く、細かい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "bucho": (0, 0, 1.1, 0.2), "keiri": (0, 0, 1.1, 0.25)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("宵闇", "よいやみ"), ("1円", "いちえん"), ("合いません", "あいません"), ("経理部長", "けいりぶちょう"), ("最後", "さいご"), ("経費", "けいひ"), ("多い", "おおい"),
             ("返す", "かえす"), ("連れて帰り", "つれてかえり"), ("お立て替え", "おたてかえ"), ("領収書", "りょうしゅうしょ"), ("宛名", "あてな"), ("上様", "うえさま"),
             ("この店", "このみせ"), ("其の六", "そのろく"), ("新人", "しんじん"), ("数える", "かぞえる"), ("数えさせる", "かぞえさせる"), ("数えねば", "かぞえねば"), ("客", "きゃく"),
             ("3時", "さんじ"), ("一生", "いっしょう"), ("帰れない", "かえれない"), ("人事部長", "じんじぶちょう"), ("甘くない", "あまくない"), ("深夜", "しんや")]
VOICE_NPY = os.path.join(HERE, "kb16_voice.npy"); LINES_JSON = os.path.join(HERE, "kb16_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: bucho,{f},70,&H00E0E0E0,&H00E0E0E0,&H00303030,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: keiri,{f},76,&H006060FF,&H006060FF,&H00101040,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_ke(t):
    h = 100.0
    if t >= TATEKAE + 0.6: h = 100 - 20 * min(1.0, (t - TATEKAE - 0.6) / 0.4)        # お立て替え
    if t >= UESAMA + 0.6: h = 80 - 25 * min(1.0, (t - UESAMA - 0.6) / 0.4)           # 上様
    if t >= REJI: h = 55 + 25 * min(1.0, (t - REJI) / 0.5)                           # 1円、合いません（回復）
    if t >= COIN: h = 80 - 80 * min(1.0, (t - COIN) / (COUNT - COIN))                # 数えさせる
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
    # ---- 冒頭の大見出し・名札
    H1 = TATEKAE - 0.1
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 58, "&H6060FF&", "異形の会社の経理部長が", 0.0, H1, 11, "", 6, "&H000040&")
    T(360, 200, 56, "&HFFFFFF&", "1円を、取り立てに来た", 0.0, H1, 11, "", 5)
    S(YOI + 0.5, BUCHO1 + 1.3, rect(150, 1160, 570, 1250), "&H101060&", "&H10&", 14, pop)
    T(360, 1185, 26, "&H8080FF&", "株式会社 丑三ツ　経理部長", YOI + 0.5, BUCHO1 + 1.3, 15, pop, 0)
    T(360, 1225, 38, "&HFFFFFF&", "鬼頭（きとう）", YOI + 0.5, BUCHO1 + 1.3, 15, pop, 3)
    NOTE(360, 1200, "※前回、採用された元・営業部長", BUCHO1 + 1.35, KEIHI + 0.9, 32)
    T(360, 560, 110, "&H3030FF&", "¥1", KEIHI + 0.9, TSURETE, 14, r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)\fad(0,150)", 8, "&HFFFFFF&")
    NOTE(360, 1200, "※経理なので、1円も見のがさない", TSURETE + 0.2, SHIN1 + 0.2, 32)
    # ---- 接客バトル：経理部長のHP
    t = TATEKAE; step = 1 / 24; END_HP = COUNT + 1.0
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_ke(t)
        xa, xb = 200, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(110, 86, 28, "&HFFFFFF&", "経理部長", TATEKAE, END_HP, 13, "", 3)
    move(TATEKAE + 0.3, RYOSHU + 0.6, "接客技①", "お立て替え", "&H30D0FF&")
    move(UESAMA + 0.2, REJI - 0.1, "接客技②", "宛名は、上様", "&H30D0FF&")
    NOTE(360, 1200, "※まんざらでもない", UESAMA2 + 0.3, REJI - 0.05, 40)
    SFXT(360, 640, 160, "&H30E0FF&", "ギラッ", REJI + 0.1, 0.7, -6, "&H000080&")
    NOTE(360, 1200, "※HP、回復しました", REJI + 1.0, SONOROKU - 0.05, 40)
    S(SONOROKU + 0.2, COIN, rect(40, 440, 680, 580), "&H000000&", "&H30&", 12, r"\fad(80,100)")
    T(360, 480, 34, "&H30D0FF&", "マニュアル其の六", SONOROKU + 0.2, COIN, 13, r"\fad(80,100)", 3)
    T(360, 540, 40, "&HFFFFFF&", "数える客には、数えさせる", SONOROKU + 0.2, COIN, 13, r"\fad(80,100)", 4)
    move(KAZOERU, COIN + 0.6, "接客技③", "マニュアル其の六", "&H30D0FF&")
    SFXT(360, 700, 200, "&HE0E0E0&", "ジャラララ", COIN, 1.0, -10, "&H303030&")
    NOTE(360, 1200, "※1円玉の棒金（50枚×たくさん）", COIN + 0.3, KAZOENE - 0.02, 32)
    # 数えたカウンター
    t = KAZOENE; k = 0
    while t < ORG:
        t1 = min(ORG, t + 1 / 12)
        u = (t - KAZOENE) / (ORG - KAZOENE)
        n = int(1 + 9998 * (u ** 1.6))
        T(360, 900, 74, "&HFFFFFF&", "%d枚目" % n, t, t1, 14, "", 7)
        t = t1
    NOTE(360, 1200, "※この店は、3時になりません", GOYUKKURI + 0.3, ISSHO, 36)
    NOTE(360, 1200, "※経理部長、帰れません", ISSHO + 0.3, ORG, 40)
    # ---- 字幕（組織図の間は、図の上の空きに1行で）
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        if ORG - 0.01 <= st_ < TAG - 0.01:
            E(st_, min(en, nxt), who, r"{\an5\pos(360,40)\fs46\fad(40,100)}%s" % text.replace(r"\N", ""), 9); continue
        y_ = 1000 if st_ >= TAG - 0.01 else 1060
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1165, 30, "&H30E0FF&", "社長の正体、予想はコメントで", TAG + 0.3, END, 16, r"\fad(200,0)", 3)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, door_chime, tick, beep = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.door_chime, K11.tick, K11.beep

def soroban(t, n=6, gap=0.06):
    for k in range(n): add(tick(), t + gap * k, 0.35)

def bgm():
    beat = 60 / 96; t = 0.2; k = 0                                   # 冒頭：重い低音（鬼の経理）
    while t < TATEKAE - 0.1:
        add(B.piano(B.nf(["D2", "D2", "F2", "E2"][k % 4]), 0.5, 0.5), t, 0.08)
        if k % 4 == 0: add(B.pad([B.nf("D2"), B.nf("G#2"), B.nf("D3")], beat * 4, 400), t, 0.08)
        t += beat; k += 1
    beat = 60 / 120; t = TATEKAE; k = 0                              # 接客：とぼけた電子音
    lead = ["C5", "E5", "G5", "E5", "F5", "A5", "G5", "E5"]
    while t < REJI - 0.1:
        add(B.chip(B.nf(["C3", "F2", "G2", "C3"][(k // 4) % 4]), 0.2, 0.5), t, 0.08)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.25), t, 0.05)
        if k % 2 == 0: add(R.lp(R.kick(90, 50, 0.2, 0.05), 900), t, 0.12)
        t += beat; k += 1
    beat = 60 / 132; t = REJI; k = 0                                 # レジも合いません〜其の六：緊張
    while t < COIN - 0.1:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.16 if k % 2 == 0 else 0.06)
        if k % 4 == 0: add(B.pad([B.nf("D2"), B.nf("G#2")], beat * 4, 500), t, 0.07)
        t += beat; k += 1
    beat = 60 / 150; t = KAZOENE; k = 0                              # 数える：早まわしの電子音
    while t < ORG - 0.1:
        add(B.chip(B.nf(["C4", "D4", "E4", "G4", "E4", "D4"][k % 6]), 0.12, 0.3), t, 0.045)
        if k % 2 == 0: add(B.chip(B.nf(["C3", "G2"][(k // 4) % 2]), 0.2, 0.5), t, 0.06)
        t += beat; k += 1

def build_sfx():
    bgm()
    d1, d2 = door_chime(); add(d1, 0.0, 0.25); add(d2, 0.25, 0.25)
    soroban(YOI + 0.1, 8)
    add(K.whoosh(0.3), BUCHO1, 0.3)
    soroban(KEIHI + 0.2, 6); add(K.hit(1.6), KEIHI + 0.9, 0.5)
    add(K.whoosh(0.3), TSURETE + 0.1, 0.4)
    add(K11.plop(900), TATEKAE + 0.6, 0.4); add(K.whoosh(0.3), TATEKAE + 0.3, 0.4)
    for k in range(4): add(beep(), UESAMA - 0.4 + 0.08 * k, 0.15)                     # 領収書を打つ
    add(K.whoosh(0.3), UESAMA + 0.2, 0.4); add(K.hit(1.4), UESAMA + 0.6, 0.4)
    add(bigthud(), REJI + 0.1, 0.7); add(K.hit(2.0), REJI + 0.1, 0.5)
    add(K.whoosh(0.3), SONOROKU + 0.2, 0.4)
    add(K.hit(1.8), COIN, 0.6)
    for k in range(60): add(tick(), COIN + 0.02 + 0.015 * k + 0.004 * (k % 3), 0.45)    # ジャラララ
    for k in range(int((ORG - COUNT) / 0.07)): add(tick(), COUNT + 0.07 * k, 0.2)        # 数える音
    add(K.whoosh(0.3), ORG, 0.35); add(K.hit(1.6), ORG + 0.25, 0.4)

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
    wav = os.path.join(HERE, "kb16_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb16_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep16.mp4")
    src = os.path.join(HERE, "frames_KB16_post" if os.path.isdir(os.path.join(HERE, "frames_KB16_post")) else "frames_KB16", "%04d.png")
    fc = ("[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];"
          "[2:v]format=rgba,fade=in:st=%.2f:d=0.2:alpha=1,fade=out:st=%.2f:d=0.2:alpha=1[o2];"
          "[b][o2]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c2];[c2]ass=kb16_ui.ass[v]" % (ORG, TAG - 0.2, ORG, TAG))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb16_corp_end.png"),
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
