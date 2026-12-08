"""
make_reel_kb14.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第14話「見れば、わかるだろう」（のっぺらぼう）
  1) --voice で声（kb14_voice.npy / kb14_lines.json）
  2) create_kb14.py → post_kb6.py --src frames_KB14 --dst frames_KB14_post で絵
  3) 引数なしで 絵＋組織図＋声＋効果音＋BGM＋UI＋字幕 → kb_ep14.mp4（--ui なら音と字幕だけ）
  型：E 禁止事項（マニュアル其の四）。冒頭に第13話のあとの組織図→新たな組織「株式会社 丑三ツ」、最後に丑三ツの組織図（社長の正体は？）。制作シートは kb_eps/ep14.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB14 as LINES0
from kb14_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "nopp": (2029042369, 2029042369, -0.06, 0.92, 0.6),     # のっぺらぼう（澤原 玄二郎 close）：口がないのに、耳もとで聞こえる
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "nopp": (0, 0, 1.15, 0.3)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("酒ヲ", "さけを"), ("四天王", "してんのう"), ("全滅", "ぜんめつ"), ("首領", "しゅりょう"), ("常連", "じょうれん"), ("末端", "まったん"),
             ("6人", "ろくにん"), ("年齢確認", "ねんれいかくにん"), ("見レバ", "みれば"), ("ワカルダロウ", "わかるだろう"), ("見ても", "みても"),
             ("拝見", "はいけん"), ("コレデ", "これで"), ("18歳", "じゅうはっさい"), ("お売り", "おうり"), ("ナラバ", "ならば"), ("オマエノ顔ヲ", "おまえのかおを"),
             ("其の四", "そのよん"), ("お見せ", "おみせ"), ("当店", "とうてん"), ("新人", "しんじん"), ("返品", "へんぴん"), ("承ります", "うけたまわります"),
             ("イイ、顔", "いい、かお"), ("次は", "つぎは"), ("来る", "くる"), ("深夜", "しんや"), ("顔", "かお"), ("百鬼夜行", "ひゃっきやこう"), ("会社", "かいしゃ"), ("部長", "ぶちょう"), ("全滅", "ぜんめつ")]
VOICE_NPY = os.path.join(HERE, "kb14_voice.npy"); LINES_JSON = os.path.join(HERE, "kb14_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: nopp,{f},76,&H00E0E0E0,&H00E0E0E0,&H00303030,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_nopp(t):
    h = 100.0
    if t >= URE + 0.6: h = 100 - 40 * min(1.0, (t - URE - 0.6) / 0.4)            # 18歳 → お売りできません
    if t >= MISE + 0.6: h = 60 - 35 * min(1.0, (t - MISE - 0.6) / 0.4)           # 顔は、お見せできません
    if t >= HENPIN + 0.5: h = 25 - 25 * min(1.0, (t - HENPIN - 0.5) / 0.3)       # 返品
    return h

def build_ui(path, after=-1.0):
    ev = []
    def E(t0, t1, style, text, layer=5):
        if t1 > t0 and t0 >= after - 1e-6: ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), style, text))
    def S(t0, t1, draw, col, alpha="&H00&", layer=4, extra=""):
        E(t0, t1, "shape", r"{\an7\pos(0,0)\p1\1c%s\1a%s\bord0\shad0%s}%s{\p0}" % (col, alpha, extra, draw), layer)
    def rect(x0, y0, x1, y1): return "m %d %d l %d %d l %d %d l %d %d" % (x0, y0, x1, y0, x1, y1, x0, y1)
    def para(x0, y0, x1, y1, k=14): return "m %d %d l %d %d l %d %d l %d %d" % (x0 + k, y0, x1 + k, y0, x1, y1, x0, y1)
    def frame(x0, y0, x1, y1, w=6):
        return rect(x0, y0, x1, y1) + " " + "m %d %d l %d %d l %d %d l %d %d" % (x0 + w, y0 + w, x0 + w, y1 - w, x1 - w, y1 - w, x1 - w, y0 + w)
    pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
    big = r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)"
    blinkfx = r"\t(0,250,\1a&H70&)\t(250,500,\1a&H00&)\t(500,750,\1a&H70&)\t(750,1000,\1a&H00&)\t(1000,1250,\1a&H70&)\t(1250,1500,\1a&H00&)"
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
    # ---- 冒頭の大見出し（0秒目から）
    S(0.0, ORG1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 62, "&H30D0FF&", "顔のない客が", 0.0, ORG1, 11, "", 6, "&H000060&")
    T(360, 200, 56, "&HFFFFFF&", "お酒を、買いに来た", 0.0, ORG1, 11, "", 5)
    SFXT(520, 760, 150, "&HFFFFFF&", "トン", SAKE, 0.6, -6, "&H202020&")
    # ---- 組織図（kb13_org.png を重ねる）：前回までのあらすじ → 今夜の客
    S(ORG1, ORG_SW, para(0, 14, 370, 62, 16), "&H2020D0&", "&H00&", 16, r"\move(-330,0,0,0,0,150)")
    T(178, 38, 30, "&HFFFFFF&", "前回までの、百鬼夜行", ORG1, ORG_SW, 17, r"\move(-180,38,178,38,0,150)", 0)
    SFXT(360, 600, 170, "&H2020F0&", "壊滅", ORG1 + 0.5, ORG_SW - ORG1 - 0.5, -10, "&HFFFFFF&")
    S(ORG_REI + 0.3, BUTTON, frame(22, 862, 218, 1085, 6), "&H20E0FF&", "&H00&", 16, blinkfx)
    NOTE(470, 1010, "※今夜の客は、ここの営業", ORG_REI + 0.5, BUTTON, 36)
    # ---- 年齢確認ボタン（レジの画面）
    S(BUTTON + 0.4, MITEMO, rect(150, 360, 570, 560), "&H303030&", "&H10&", 12, pop)
    T(360, 410, 40, "&HFFFFFF&", "20歳以上ですか？", BUTTON + 0.4, MITEMO, 13, pop, 0)
    S(BUTTON + 0.4, MITEMO, rect(270, 455, 450, 535), "&H30B030&", "&H00&", 13, pop)
    T(360, 495, 48, "&HFFFFFF&", "はい", BUTTON + 0.4, MITEMO, 14, pop, 3, "&H105010&")
    NOTE(360, 1200, "※よく言われます", MIREBA + 0.8, MITEMO, 40)
    NOTE(360, 1200, "※顔が、ないので", MITEMO + 0.8, HAIKEN, 40)
    # ---- 違反：顔をとられる
    SFXT(360, 560, 200, "&HFFFFFF&", "スッ", STEAL, 0.6, -4, "&H202020&")
    S(STEAL + 0.3, KOREDE, rect(40, 330, 680, 470), "&H000000&", "&H30&", 12, r"\fad(80,100)")
    T(360, 370, 34, "&H30D0FF&", "マニュアル其の四", STEAL + 0.3, KOREDE, 13, r"\fad(80,100)", 3)
    T(360, 430, 38, "&HFFFFFF&", "顔のない客に、顔を見せてはいけない", STEAL + 0.3, KOREDE, 13, r"\fad(80,100)", 4)
    T(560, 520, 110, "&H2020F0&", "違反", STEAL + 0.5, KOREDE, 17, big + r"\frz-12", 8, "&HFFFFFF&")
    NOTE(360, 1200, "※新人の顔、とられました", NNN + 0.2, KOREDE, 38)
    # ---- 接客バトル：のっぺらぼうのHPだけ
    t = SAI18; step = 1 / 24; END_HP = KO + 1.2
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_nopp(t)
        xa, xb = 200, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(110, 86, 28, "&HFFFFFF&", "のっぺらぼう", SAI18, END_HP, 13, "", 3)
    move(SAI18 + 0.3, NARABA, "接客技①", "年齢確認：その顔は18歳", "&H30D0FF&")
    move(MANUAL + 0.2, TOUTEN, "接客技②", "マニュアル其の四", "&H30D0FF&")
    move(HENPIN, BOKU, "接客技③", "返品、承ります", "&H30D0FF&")
    NOTE(360, 1200, "※レイは、ずっと目を閉じています", MANUAL + 0.4, TOUTEN, 34)
    SFXT(360, 600, 190, "&H30E0FF&", "ペタッ", HENPIN + 0.35, 0.6, 8, "&H0050A0&")
    T(360, 640, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※顔は、新人に戻りました", KO + 0.4, MASK, 38)
    NOTE(360, 1200, "※自分で、描きました", IIKAO, ORG2, 40)
    # ---- 組織図の更新（kb14_org.png）
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1060
        if ORG1 - 0.01 <= st_ < ORG_SW: y_ = 1110
        if ORG_SW <= st_ < BUTTON - 0.01: y_ = 1180
        if ORG2 - 0.01 <= st_ < TAG - 0.01: y_ = 560
        if st_ >= TAG - 0.01: y_ = 1000
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1165, 30, "&H30E0FF&", "社長の正体、予想はコメントで", TAG + 0.3, END, 16, r"\fad(200,0)", 3)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, door_chime, tick, beep = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.door_chime, K11.tick, K11.beep

def bgm():
    beat = 60 / 72; t = 0.3; k = 0                                   # 冒頭：しずかで不気味（のっぺらぼう）
    while t < BUTTON - 0.1:
        if k % 4 == 0: add(B.pad([B.nf("C3"), B.nf("D#3"), B.nf("F#3")], beat * 4, 400), t, 0.09)
        add(B.piano(B.nf(["C5", "F#4", "C5", "G4"][k % 4]), 1.0, 0.4), t, 0.025)
        t += beat; k += 1
    beat = 60 / 120; t = BUTTON; k = 0                               # 接客：とぼけた電子音
    lead = ["C5", "E5", "G5", "E5", "F5", "A5", "G5", "E5"]
    while t < STEAL - 0.1:
        add(B.chip(B.nf(["C3", "F2", "G2", "C3"][(k // 4) % 4]), 0.2, 0.5), t, 0.08)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.25), t, 0.05)
        if k % 2 == 0: add(R.lp(R.kick(90, 50, 0.2, 0.05), 900), t, 0.12)
        t += beat; k += 1
    add(X.braam(2.4, 32.7), STEAL, 0.45)                             # 顔をとられる
    beat = 60 / 140; t = SAI18; k = 0                                # 接客バトル
    while t < KO - 0.05:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.2 if k % 2 == 0 else 0.07)
        if k % 2 == 1: add(B.chip(B.nf(["A4", "C5", "E5", "D5", "C5", "B4", "A4", "E4"][(k // 2) % 8]), 0.14, 0.25), t, 0.045)
        if k % 4 == 0: add(B.chip(B.nf("A2"), 0.4, 0.5), t, 0.08)
        t += beat; k += 1
    for k, n in enumerate(["C4", "E4", "G4", "C5", "B4", "G4"]):     # マスク：ほっこり
        add(B.piano(B.nf(n), 1.4, 0.6), MASK + 0.6 * k, 0.05)

def build_sfx():
    bgm()
    add(K11.softthud(), SAKE, 0.6); add(K11.plop(300), SAKE + 0.02, 0.3)          # 缶をトン
    add(K.whoosh(0.3), ORG1, 0.35); add(K.hit(1.6), ORG_REI + 0.2, 0.4)
    add(K.whoosh(0.2), BUTTON + 0.4, 0.3); add(beep(), BUTTON + 0.45, 0.4)
    add(K.hit(1.4), MITEMO + 0.7, 0.35)
    add(K.whoosh(0.5), STEAL - 0.05, 0.5); add(bigthud(), STEAL + 0.5, 0.6); add(K.hit(2.0), STEAL + 0.5, 0.6)
    add(K.whoosh(0.3), SAI18 + 0.3, 0.4); add(K.hit(1.8), URE + 0.6, 0.6)
    add(K.whoosh(0.4), NARABA + 0.2, 0.4)
    add(K.whoosh(0.3), MANUAL + 0.2, 0.4); add(K.hit(1.8), MISE + 0.6, 0.6)
    add(K.whoosh(0.3), HENPIN, 0.4); add(K11.plop(900), HENPIN + 0.35, 0.5); add(K.whoosh(0.5), HENPIN + 0.6, 0.5)
    add(ko_bell(), KO, 0.5); add(K.hit(2.0), KO, 0.8)
    add(K11.twinkle(), IIKAO + 0.1, 0.35)
    add(K.whoosh(0.3), ORG2, 0.35); add(K.hit(1.6), ORG2 + 0.25, 0.4)
    d1, d2 = door_chime(); add(d1, ORG2 - 0.2, 0.3); add(d2, ORG2 + 0.05, 0.3)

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
    wav = os.path.join(HERE, "kb14_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb14_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep13.mp4")
    src = os.path.join(HERE, "frames_KB14_post" if os.path.isdir(os.path.join(HERE, "frames_KB14_post")) else "frames_KB14", "%04d.png")
    fc = ("[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];"
          "[2:v]format=rgba,fade=in:st=%.2f:d=0.15:alpha=1[o1];"
          "[3:v]format=rgba,fade=out:st=%.2f:d=0.15:alpha=1[o3];"
          "[4:v]format=rgba,fade=in:st=%.2f:d=0.2:alpha=1,fade=out:st=%.2f:d=0.2:alpha=1[o2];"
          "[b][o1]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c1];[c1][o3]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c0];"
          "[c0][o2]overlay=x=0:y=0:enable='between(t,%.2f,%.2f)'[c2];"
          "[c2]ass=kb14_ui.ass[v]"
          % (ORG1, BUTTON - 0.15, ORG2, TAG - 0.2, ORG1, ORG_SW, ORG_SW, BUTTON, ORG2, TAG))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb14_org_open.png"),
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb14_corp_open.png"),
                    "-loop", "1", "-framerate", str(FPS), "-i", os.path.join(HERE, "kb14_corp_end.png"),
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
