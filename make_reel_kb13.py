"""
make_reel_kb13.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第13話「99万ポイントの客」（百鬼夜行の首領）
  1) --voice で声（kb13_voice.npy / kb13_lines.json）
  2) create_kb13.py → post_kb6.py --src frames_KB13 --dst frames_KB13_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep13.mp4（--ui なら音と字幕だけ）
  型：C 接客一本（戦わずに勝つ）。制作シートは kb_eps/ep13.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB13 as LINES0
from kb13_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "boss": (1310138979, 1310138979, -0.08, 0.85, 1.0),     # 首領（阿井田 茂 Heavy）：ひくく、おもい
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "boss": (0, 0, 1.2, 0.35)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("99万ポイント", "きゅうじゅうきゅうまんポイント"), ("500ポイント", "ごひゃくポイント"), ("2時59分", "にじ、ごじゅうきゅうふん"),
             ("二千日", "にせんにち"), ("1回", "いっかい"), ("通ウ", "かよう"), ("使ウ", "つかう"), ("買ウ", "かう"), ("コノ店ヲ", "このみせを"),
             ("ナラバ", "ならば"), ("頼ム", "たのむ"), ("来ル", "くる"), ("マタ", "また"), ("肉マン", "にくまん"), ("一ツ", "ひとつ"), ("今日", "きょう"),
             ("本日", "ほんじつ"), ("有効期限", "ゆうこうきげん"), ("全部", "ぜんぶ"), ("ウマイ", "うまい"), ("ナニ", "なに"), ("深夜", "しんや"),
             ("ご利用", "ごりよう"), ("買える", "かえる"), ("温め", "あたため")]
VOICE_NPY = os.path.join(HERE, "kb13_voice.npy"); LINES_JSON = os.path.join(HERE, "kb13_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: boss,{f},80,&H004848FF,&H004848FF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,9,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

def hp_boss(t):
    h = 100.0
    if t >= JOUGEN + 0.6: h = 100 - 45 * min(1.0, (t - JOUGEN - 0.6) / 0.4)          # 上限500pt
    if t >= KAYOU + 1.2: h = 55 + 45 * min(1.0, (t - KAYOU - 1.2) / 0.5)            # 二千日通う → 全回復
    if t >= HONJITSU + 0.6: h = 100 - 90 * min(1.0, (t - HONJITSU - 0.6) / 0.5)      # 有効期限は本日
    if t >= SHIKKOU: h = 10 - 10 * min(1.0, (t - SHIKKOU) / 0.25)                   # 失効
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
    big = r"\fscx190\fscy190\t(0,110,\fscx100\fscy100)"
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
    H1 = REI1 - 0.1
    S(0.0, H1, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 62, "&H30D0FF&", "百鬼夜行の首領が", 0.0, H1, 11, "", 6, "&H000060&")
    T(360, 200, 56, "&HFFFFFF&", "ポイントを、使いに来た", 0.0, H1, 11, "", 5)
    SFXT(330, 640, 200, "&H30E0FF&", "ドン！", THRUST, 0.8, -8, "&H0000A0&")
    T(360, 520, 110, "&H40FFFF&", "999,999pt", THRUST + 0.35, BOSS1 + 1.2, 14, big + r"\i1\fad(0,150)", 8, "&H105020&")
    NOTE(360, 1200, "※店ごと、買う気です", KAU + 0.6, REI1 - 0.1, 40)
    # ---- 接客バトル：首領のHPだけ（レイは一度も攻撃されない）
    t = REI1; step = 1 / 24; END_HP = SHIKKOU + 1.4
    y0, y1 = 70, 102
    while t < END_HP:
        t1 = t + step; hk = hp_boss(t)
        xa, xb = 160, 696
        S(t, t1, para(xa - 4, y0 - 4, xb + 4, y1 + 4), "&H101010&", "&H20&", 11)
        S(t, t1, para(xa, y0, xa + (xb - xa) * hk / 100, y1), "&H30E070&" if hk > 30 else "&H3030F0&", "&H00&", 12)
        t = t1
    T(100, 86, 30, "&HFFFFFF&", "首領", REI1, END_HP, 13, "", 3)
    move(JOUGEN, NANI, "接客技①", "ご利用上限 1回500pt", "&H30D0FF&")
    SFXT(380, 600, 160, "&H4060FF&", "ガアアア", NANI, 0.9, -6, "&H000060&")
    T(470, 150, 50, "&H30FF60&", "全回復", KAYOU + 1.2, NAO, 14, pop + r"\i1", 5, "&H004000&")
    NOTE(360, 1200, "※意外と、まじめ", KAYOU + 0.8, NAO - 0.05, 40)
    move(HONJITSU, KYOU + 0.4, "接客技②", "有効期限は、本日", "&H30D0FF&")
    T(360, 520, 120, "&H3030FF&", "のこり1分", KYOU + 0.1, NIKUMAN, 14, big + r"\i1", 8, "&HFFFFFF&")
    move(ATATAME, TANOMU + 0.6, "接客技③", "温めますか？", "&H30D0FF&")
    SFXT(360, 640, 230, "&H2020F0&", "失効", SHIKKOU, 1.0, -12, "&HFFFFFF&")
    T(360, 640, 190, "&H2020F0&", "K.O.", SHIKKOU + 0.9, SHIKKOU + 2.0, 17, big + r"\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    NOTE(360, 1200, "※戦わずに、勝った", SHIKKOU + 1.0, UMAI, 40)
    NOTE(360, 1200, "※300年、貯めました", UMAI + 0.2, CARD2, 40)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1060
        if st_ >= TAG - 0.01: y_ = 1000
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud, ko_bell, door_chime, tick, beep = K11.tone, K11.sweep, K11.bigthud, K11.ko_bell, K11.door_chime, K11.tick, K11.beep
def roar(sec=1.2):
    tt = R.tt(sec); return (R.lp(R.noise(sec), 380) * 1.4 + K11.sweep(90, 55, sec) * 0.6) * np.minimum(1, tt / 0.08) * np.exp(-tt / (sec * 0.6))

def bgm():
    beat = 60 / 90; t = THRUST + 0.4; k = 0                         # 冒頭：おもいドラム（首領）
    while t < REI1 - 0.1:
        add(R.lp(R.kick(60, 30, 0.6, 0.18), 500), t, 0.38 if k % 2 == 0 else 0.18)
        if k % 4 == 0: add(B.pad([B.nf("D2"), B.nf("A2"), B.nf("D#3")], beat * 4, 450), t, 0.11)
        t += beat; k += 1
    add(X.braam(2.0, 36.7), KAU, 0.45)
    beat = 60 / 120; t = REI1; k = 0                                 # 接客：とぼけた電子音（レイのペース）
    lead = ["C5", "E5", "G5", "E5", "F5", "A5", "G5", "E5"]
    while t < NAO - 0.1:
        if not (NANI <= t < NANI + 0.9):
            add(B.chip(B.nf(["C3", "F2", "G2", "C3"][(k // 4) % 4]), 0.2, 0.5), t, 0.08)
            if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.16, 0.25), t, 0.05)
            if k % 2 == 0: add(R.lp(R.kick(90, 50, 0.2, 0.05), 900), t, 0.12)
        t += beat; k += 1
    # なお、有効期限は → 音が引いて、秒針だけ（tick は build_sfx）
    beat = 60 / 168; t = KYOU; k = 0                                 # あせり：はやい
    while t < SHIKKOU - 0.05:
        add(R.lp(R.kick(90, 45, 0.2, 0.06), 1000), t, 0.2 if k % 2 == 0 else 0.07)
        add(B.chip(B.nf(["E5", "F5", "E5", "D#5"][k % 4]), 0.12, 0.25), t, 0.05)
        if k % 4 == 0: add(B.chip(B.nf("E2"), 0.4, 0.5), t, 0.08)
        t += beat; k += 1
    for k, n in enumerate(["A3", "C4", "E4", "A4", "G4", "E4", "C4", "D4"]):  # 肉まん：しずかなピアノ（哀愁）
        add(B.piano(B.nf(n), 1.6, 0.6), UMAI - 0.6 + 0.7 * k, 0.05)

def build_sfx():
    bgm()
    add(K.whoosh(0.2), 0.0, 0.5); add(bigthud(), THRUST, 1.3); add(K.hit(2.2), THRUST, 0.9)
    for k in range(6): add(beep(), THRUST + 0.35 + 0.07 * k, 0.25, 0.3 * (-1) ** k)      # レジが ピピピピ
    add(roar(1.0), KAU + 0.4, 0.5); add(K11.bones(0.8, 18, 5), KAU + 0.5, 0.25)          # 棚がゆれる
    add(K.whoosh(0.3), REI1 - 0.2, 0.3)
    add(K.whoosh(0.3), JOUGEN, 0.4); add(beep(), JOUGEN + 0.5, 0.5); add(K.hit(1.6), JOUGEN + 0.6, 0.6)
    add(roar(1.2), NANI, 0.9)
    add(K11.twinkle(), KAYOU + 1.2, 0.4)
    for k in range(int((SHIKKOU - NAO) * 2)): add(tick(), NAO + 0.5 * k, 0.35)          # 秒針
    add(K.whoosh(0.3), HONJITSU, 0.4); add(K.hit(1.8), HONJITSU + 0.6, 0.7)
    add(X.braam(1.2, 30.9), KYOU, 0.35)
    for k in range(10): add(K11.softthud(), SHIN2 - 0.4 + 0.15 * k, 0.15)               # 首領、小走り
    add(K.whoosh(0.3), ATATAME, 0.3)
    add(K.hit(2.4), SHIKKOU, 1.0); add(bigthud(), SHIKKOU + 0.05, 0.8); add(ko_bell(), SHIKKOU + 0.9, 0.5); add(K.hit(2.0), SHIKKOU + 0.9, 0.8)
    add(bigthud(), SHIKKOU + 1.3, 0.5)                                                  # 首領、すわりこむ
    add(K11.plop(700), CARD2 + 0.4, 0.3)
    d1, d2 = door_chime(); add(d1, MATA + 1.0, 0.35); add(d2, MATA + 1.25, 0.35)
    for k in range(5): add(K11.softthud(), MATA + 0.2 + 0.35 * k, 0.2)
    add(tick(), CLOCK2 + 0.3, 0.5)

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
    wav = os.path.join(HERE, "kb13_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb13_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep13.mp4")
    src = os.path.join(HERE, "frames_KB13_post" if os.path.isdir(os.path.join(HERE, "frames_KB13_post")) else "frames_KB13", "%04d.png")
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-framerate", str(FPS), "-i", src, "-i", wav,
                    "-vf", "tpad=stop_mode=clone:stop_duration=0.5,ass=kb13_ui.ass", "-map", "0:v", "-map", "1:a",
                    "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                    "-af", "loudnorm=I=-14:TP=-1.5:LRA=11,aresample=192000,alimiter=limit=0.75:level=false,aresample=48000",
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
