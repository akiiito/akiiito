"""
make_reel_kb21.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第21話「温めますか？」（ターボババア）
  1) --voice で声（kb21_voice.npy / kb21_lines.json）
  2) create_kb21.py → post_kb6.py --src frames_KB21 --dst frames_KB21_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep20.mp4（--ui なら音と字幕だけ）
  型：C 接客一本。§19 C2（2択の分かれ道）＋F2回収・F3・F4。制作シートは kb_eps/ep21.md
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB21 as LINES0
from kb21_timing import *
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
DUR = END; TAIL = 0.0
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "baba": (1717361474, 1717361474, -0.07, 1.2, 1.45),      # ターボババア：みちのくあいり（怒り）を低く・早口に
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "baba": (0, 0, 1.15, 0.03)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = list(LINES0)
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ += [("のり弁", "のりべん"), ("急いで", "いそいで"), ("温め", "あたため"), ("30秒", "さんじゅうびょう"), ("待てない", "まてない"),
             ("先輩", "せんぱい"), ("店内", "てんない"), ("3周", "さんしゅう"), ("熱がって", "あつがって"), ("来る", "くる"), ("公開", "こうかい"), ("短すぎる", "みじかすぎる"), ("次は", "つぎは"), ("待ちます", "まちます")]
VOICE_NPY = os.path.join(HERE, "kb21_voice.npy"); LINES_JSON = os.path.join(HERE, "kb21_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: baba,{f},70,&H00F0B0FF,&H00F0B0FF,&H00501050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

LAPS = [LAP + k * (LAP_END - LAP) / 3 for k in range(3)]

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
    def flash(t0, col="&HFFFFFF&"):
        S(t0, t0 + 0.25, rect(0, 0, 720, 1280), col, "&H60&", 19, r"\fad(0,220)")
    # ---- 冒頭：見出し＋前回の答え（§19 F2 の回収）
    S(0.0, ATAME, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, ATAME, 11, "", 5)
    T(360, 200, 56, "&HF080FF&", "時速100kmの客", 0.0, ATAME, 11, "", 6, "&H400040&")
    flash(0.55); SFXT(380, 560, 130, "&H30E0FF&", "ドガァン", 0.55, 0.8, -8)
    NOTE(360, 1200, "※前回の答え：ターボババア", 0.9, MATENAI - 0.05, 36)
    # 当てた人（ユーザー確認 2026-12-09：なし）→ 次からは公開までに当てた人を表彰する
    S(ATAME, DOU - 0.05, rect(40, 70, 680, 250), "&H000000&", "&H30&", 10, pop + r"\fad(60,120)")
    T(360, 125, 50, "&HFFFFFF&", "当てた人：なし", ATAME, DOU - 0.05, 11, pop + r"\fad(60,120)", 5)
    T(360, 190, 30, "&H30E0FF&", "※次の話の公開までに当てた人は、", ATAME + 0.3, DOU - 0.05, 11, r"\fad(120,120)", 3)
    T(360, 230, 30, "&H30E0FF&", "動画の中で表彰します", ATAME + 0.3, DOU - 0.05, 11, r"\fad(120,120)", 3)
    NOTE(360, 1200, "※メタ発言です", META + 0.4, META2 - 0.05, 36)
    NOTE(360, 1200, "※1日2〜4本、投稿しています", META2 + 0.1, DOU - 0.05, 36)   # ユーザー指示：公開までが短い理由（フォローのきっかけにも）
    # ---- §19 C2：2択の分かれ道（画面が止まる）
    F0, F1 = FREEZE, FREEZE_END
    S(F0, F1, rect(0, 0, 720, 1280), "&H000000&", "&H70&", 10, r"\fad(80,0)")
    S(F0, F1, rect(40, 250, 680, 360), "&H000000&", "&H20&", 11, pop)
    T(360, 305, 60, "&HFFFFFF&", "レイは、どうする？", F0, F1, 12, pop, 5)
    for k, (lab, txt, col) in enumerate((("A", "温める", "&H3060FF&"), ("B", "温めない", "&HFF9030&"))):
        x0 = 60 + k * 320; y0 = 520
        S(F0 + 0.15 * k, F1, rect(x0, y0, x0 + 280, y0 + 200), col, "&H00&", 11, pop)
        T(x0 + 140, y0 + 60, 70, "&HFFFFFF&", lab, F0 + 0.15 * k, F1, 12, pop, 5)
        T(x0 + 140, y0 + 145, 52 if k == 0 else 46, "&HFFFFFF&", txt, F0 + 0.15 * k, F1, 12, pop, 4)
    T(360, 860, 40, "&HFFFFFF&", "（答えは、このあとすぐ）", F0 + 0.4, F1, 12, "", 3)
    T(360, 160, 44, "&H30E0FF&", "一時停止して、考えてね", F0 + 0.3, F1, 12, "", 4)
    # 答え（A）
    S(ATATAME, ATATAME + 1.1, rect(470, 230, 690, 330), "&H3060FF&", "&H00&", 14, pop)
    T(580, 280, 48, "&HFFFFFF&", "答え：A", ATATAME, ATATAME + 1.1, 15, pop, 4)
    # ---- 接客技③（第20話の①②の続き：§19 F3）
    move(SHU3, LAP + 0.3, "接客技③", "店内3周レンジ", "&HFFC060&")
    for k, t0 in enumerate(LAPS):
        T(360, 640, 170, "&H30E0FF&", "%d周" % (k + 1), t0 + 0.05, t0 + (LAP_END - LAP) / 3 - 0.05, 17,
          r"\fscx160\fscy160\t(0,100,\fscx100\fscy100)\i1\frz-6", 10, "&H002060&")
    SFXT(360, 330, 110, "&HFFFFFF&", "ビュン", LAP + 0.1, 0.6, 6)
    NOTE(360, 1200, "※時速100km × 3周", LAP + 0.2, LAP_END, 38)
    SFXT(520, 520, 150, "&H30E0FF&", "チン", LAP_END + 0.1, 0.9, 8)
    NOTE(360, 1200, "※空気で、温まりました", ATSU + 0.3, NEKO - 0.05, 36)
    NOTE(360, 1200, "※レイは、猫舌です", NEKO + 0.5, MATA - 0.05, 40)
    SFXT(380, 520, 130, "&HFFFFFF&", "ビュン", EXIT, 0.6, -6)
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
def glass(sec=0.9):
    """ガラスがゆれる（自動ドアに体当たり）"""
    tt = R.tt(sec); y = sum(np.sin(2 * np.pi * f * tt) * np.exp(-tt / (0.25 + 0.1 * k)) for k, f in enumerate([2300, 3150, 4400, 5200]))
    return (y * 0.15 + R.hp(R.noise(sec), 3000) * np.exp(-tt / 0.06) * 0.5)
def wind(sec):
    tt = R.tt(sec); env = 0.6 + 0.4 * np.sin(2 * np.pi * 3 * tt) ** 2
    return R.bp(R.noise(sec), 300, 2500) * env * np.minimum(1, np.minimum(tt / 0.1, (sec - tt) / 0.2)) * 0.5
def clock_ticks(sec):
    out = np.zeros(R.n_(sec)); k = 0.0
    while k < sec - 0.05:
        s = K11.tick(); a = R.n_(k); out[a:a + len(s)] += s[: len(out) - a]; k += 0.3
    return out

def bgm():
    beat = 60 / 150; t = 0.6; k = 0                                   # 来店〜2択の前：せわしない電子音
    bass = ["C3", "C3", "G2", "A#2"]; lead = ["G4", "A#4", "C5", "D#5", "C5", "A#4", "G4", "F4"]
    while t < FREEZE - 0.1:
        add(B.chip(B.nf(bass[(k // 2) % 4]), 0.14, 0.45), t, 0.06)
        if k % 2 == 0: add(B.chip(B.nf(lead[(k // 2) % 8]), 0.12, 0.25), t, 0.035)
        if k % 2 == 0: add(R.lp(R.kick(120, 50, 0.2, 0.06), 1200), t, 0.15)
        t += beat; k += 1
    beat = 60 / 180; t = ATATAME + 0.2; k = 0                         # 「温めます」〜3周：もっと速く
    while t < LAP_END:
        add(B.chip(B.nf(["C3", "D#3", "F3", "G3"][(k // 4) % 4]), 0.12, 0.45), t, 0.06)
        if k % 2 == 1: add(B.chip(B.nf(lead[(k // 2) % 8]) * 2, 0.1, 0.22), t, 0.035)
        add(R.lp(R.kick(120, 50, 0.2, 0.06), 1200), t, 0.17 if t >= LAP else 0.1)
        t += beat; k += 1
    beat = 60 / 84; t = ATSU + 0.4; k = 0                             # あつあつ〜：ほっこり
    prog = [["F2", "A3", "C4", "F4"], ["C3", "G3", "C4", "E4"], ["D2", "A3", "D4", "F4"], ["A#2", "F3", "A#3", "D4"]]
    while t < TAG - 1.3:
        ch = prog[(k // 4) % 4]
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ch[:3]], beat * 4, 500), t, 0.06)
        add(B.music_box(B.nf(ch[1 + k % 3]) * 2, 0.6), t, 0.04)
        t += beat; k += 1
    add(B.music_box(B.nf("F5"), 1.2), t, 0.05); add(B.piano(B.nf("F2"), 1.2, 0.5), t, 0.05)   # 途中で切らずに終える

def build_sfx():
    bgm()
    add(wind(0.7), 0.0, 0.5); add(K.whoosh(0.4), 0.0, 0.5)
    add(glass(), 0.05, 0.6); add(bigthud(), 0.55, 0.5); add(K.hit(1.6), 0.55, 0.45)
    add(sweep(1800, 500, 0.35) * 0.4, 0.4, 0.3)                       # キキーッ（急ブレーキ）
    add(K.whoosh(0.25), ATAME, 0.25)
    add(K.whoosh(0.3), DOU, 0.3)
    add(K11.tape_stop(0.4), FREEZE - 0.05, 0.4); add(clock_ticks(FREEZE_END - FREEZE - 0.1), FREEZE + 0.1, 0.5)
    add(K11.pinpon(), ATATAME, 0.4)
    add(K.whoosh(0.3), SHU3, 0.35); add(K11.plop(700), SHU3 + 1.4, 0.3)
    add(wind(LAP_END - LAP), LAP, 0.55)
    for t0 in LAPS:
        add(K.whoosh(0.35, 300, 5000), t0, 0.5); add(K.whoosh(0.3, 500, 7000), t0 + (LAP_END - LAP) / 6, 0.35)
    add(K11.chiin(), LAP_END + 0.1, 0.55)                             # レンジの「チン」
    add(K11.plop(900), NEKO + 0.1, 0.35); add(K.hit(0.6), NEKO + 0.1, 0.2)
    add(K.whoosh(0.3), HANNO, 0.3)
    add(wind(0.6), EXIT, 0.5); add(K.whoosh(0.5), EXIT, 0.5); add(glass(0.6), EXIT + 0.1, 0.3)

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
    add(K11.chiin() * 0.5, TAG + 2.1, 0.25)                                   # 最後：レンジの「チン」（小さく）
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb21_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb21_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep21.mp4")
    src = os.path.join(HERE, "frames_KB21_post" if os.path.isdir(os.path.join(HERE, "frames_KB21_post")) else "frames_KB21", "%04d.png")
    fc = "[0:v]tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb21_ui.ass[v]"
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
