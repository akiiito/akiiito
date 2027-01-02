"""
make_tt49.py ― TikTok専用：第三者目線の低い男性ナレーション版（第49話「砂は、お持ち帰りですか」砂かけ婆）
  本人 2027-01-03 00:07 の方針：既存アニメのクリアな素材（字幕なしの元フレーム frames_KB49v3_post）から再編集。
  ・冒頭0.5秒から状況と未解決のゴール（砂を止められるか）・1秒以内に異変・3〜7秒で制約（相手は天井・手が届かない）
  ・進捗の可視化（カウンターの砂 0.2kg → 1.5kg → 0kg）・最後に解決とオチ
  ・キャラの台詞は使わない（声はナレーターだけ）・古い字幕は出ない（元フレームに字幕はない）・第50話のネタバレ（予告）は入れない
  ・声：AivisSpeech「宗周定昌」（ACML 1.0・商用可・特定人物の真似ではない）。効果音はすべてこのスクリプトで合成。曲なし。
  python make_tt49.py [--out tt_ep49_narr.mp4] [--spk 1143949696]
"""
import os, sys, io, json, wave, re, subprocess, urllib.request, urllib.parse
import numpy as np, cv2
from scipy.signal import lfilter, resample_poly
HERE = os.path.dirname(os.path.abspath(__file__))
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
SRC = os.path.join(HERE, "frames_KB49v3_post"); OUT = os.path.join(HERE, arg("--out", "tt_ep49_narr.mp4"))
SPK = int(arg("--spk", "1143949696")); SPEED = float(arg("--speed", "1.48"))
FPS = 24; SR = 48000; W, H = 1080, 1920
# ---------------------------------------------------------------- 台本（ナレーション, 元の区間[秒], 注目点(x,y 0〜1), 動き, 大きい字幕）
SEG = [
    ("深夜2時。コンビニのレジに、砂が降ってきた。", (0.0, 1.0), (0.5, 0.35), "in",   "深夜2時、{Y}砂が降ってきた"),
    ("新人は、一撃で目をやられた。",               (0.6, 2.4), (0.5, 0.40), "push", "新人、{Y}目をやられる"),
    ("犯人は天井の老婆、砂かけ婆。", (4.3, 7.4), (0.5, 0.30), "in",   "犯人は{Y}天井の老婆"),
    ("相手は天井。手が届かない。",               (2.5, 4.2), (0.5, 0.42), "push", "相手は天井。{Y}手が届かない"),
    ("砂は増え続け、カウンターは1.5キロ。", (7.6, 9.9), (0.5, 0.45), "in", "砂、{Y}1.5kg"),
    ("目つぶしを受けても、先輩は無表情。", (10.0, 12.9), (0.5, 0.40), "push", "目つぶし！{Y}でも無表情"),
    ("手に取ったのは、ほうき。",       (13.0, 13.9), (0.45, 0.55), "in",  "手に取ったのは{Y}ほうき"),
    ("砂を集めて袋に詰め、お持ち帰りで返した。", (13.9, 16.4), (0.45, 0.55), "push", "砂は{Y}お持ち帰り"),
    ("砂はゼロ。一件落着…と思われた。", (16.5, 18.9), (0.5, 0.45), "in", "砂、{Y}0kg"),
    ("天井には、まだ、もう一人いた。",             (19.0, 20.3), (0.5, 0.45), "in",   "天井に、{Y}もう一人"),
]
TAIL = 1.5            # 最後の絵を見せる（ゆっくり寄る）
SAND = [(0, 0.2), (4, 0.2), (4, 0.2)]   # 表示用：区間番号ごとのカウンターの砂（下で補間）

def tts(text, speed):
    q = urllib.parse.urlencode({"text": text, "speaker": SPK})
    aq = json.loads(urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:10101/audio_query?" + q, method="POST"), timeout=120).read())
    aq["speedScale"] = speed; aq["intonationScale"] = 1.0; aq["pitchScale"] = -0.02
    aq["prePhonemeLength"] = 0.02; aq["postPhonemeLength"] = 0.05
    if "pauseLengthScale" in aq: aq["pauseLengthScale"] = 0.45
    wav = urllib.request.urlopen(urllib.request.Request("http://127.0.0.1:10101/synthesis?speaker=%d" % SPK, data=json.dumps(aq).encode(), headers={"Content-Type": "application/json"}), timeout=300).read()
    w = wave.open(io.BytesIO(wav)); sr = w.getframerate(); x = np.frombuffer(w.readframes(w.getnframes()), "<i2").astype(np.float64) / 32768
    if w.getnchannels() == 2: x = x.reshape(-1, 2).mean(1)
    return resample_poly(x, SR, sr) if sr != SR else x

# ---------------------------------------------------------------- 声を作って、区間の長さを声に合わせる（カットは声の頭にそろえる）
cache = os.path.join(HERE, "tt_ep49_voice_cache.json")
voices = []; starts = []; t = 0.12
for i, (txt, src, foc, mv, tel) in enumerate(SEG):
    x = tts(txt, SPEED); voices.append(x)
    starts.append(t); t += len(x) / SR + (0.12 if i < len(SEG) - 1 else 0.0)
DUR = t + TAIL; N = int(DUR * SR); NF = int(round(DUR * FPS))
cuts = [0.0] + [s - 0.06 for s in starts[1:]] + [DUR]     # 画は声の少し前で切り替える
voice = np.zeros(N)
for s, x in zip(starts, voices):
    i0 = int(s * SR); voice[i0:i0 + len(x)] += x[: N - i0]
print("尺 %.2f 秒" % DUR)

# ---------------------------------------------------------------- 映像：元フレームを寄り・引き・短いカットに再編集（1080x1920・字幕なしの元絵）
def src_frame(ts):
    k = int(np.clip(round(ts * FPS), 0, 597)) + 1
    return cv2.imread(os.path.join(SRC, "%04d.png" % k))
sand_keys = [(0.0, 0.2), (cuts[4], 0.2), (cuts[5], 1.5), (cuts[7], 1.5), (cuts[8], 0.0), (DUR, 0.0)]
def sand_at(tt):
    for (a, va), (b, vb) in zip(sand_keys, sand_keys[1:]):
        if a <= tt < b:
            if va == vb: return va
            u = (tt - a) / (b - a); return va + (vb - va) * min(1, u * 1.3)
    return sand_keys[-1][1]
def frames():
    for f in range(NF):
        tt = f / FPS
        k = max(i for i in range(len(SEG)) if cuts[i] <= tt)
        a, b = cuts[k], cuts[k + 1]; u = (tt - a) / (b - a)
        s0, s1 = SEG[k][1]; mv = SEG[k][3]; fx, fy = SEG[k][2]
        span = b - a; srcspan = s1 - s0
        rate = min(1.6, max(0.55, srcspan / span))          # 元の動きを速め／遅め（止めない）
        ts = min(s1, s0 + (tt - a) * rate)
        im = src_frame(ts).astype(np.float32)
        if mv == "in":      z = 1.0 + 0.22 * np.exp(-(tt - a) / 0.09) + 0.05 * u      # 切り替わりで一瞬ぐっと寄ってから落ち着く
        else:               z = 1.06 + 0.10 * u                                       # ゆっくり押し込む
        if k == len(SEG) - 1: z = 1.0 + 0.22 * np.exp(-(tt - a) / 0.09) + 0.18 * u  # 最後：さかさまの顔へ寄る
        M = cv2.getRotationMatrix2D((fx * W, fy * H), 0, z)
        M[0, 2] += (W / 2 - fx * W) * (1 - 1 / z) * 0.0
        im = cv2.warpAffine(im, M, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
        # 切り替わりの白い一瞬（ごく弱い・2コマ）
        if 0 <= tt - a < 2 / FPS and k > 0: im = im * 0.85 + 255 * 0.15
        yield np.clip(im, 0, 255).astype(np.uint8)

# ---------------------------------------------------------------- 効果音（合成のみ）：砂・切り替え・ほうき・袋・最後の低い一撃
rng = np.random.default_rng(49); tA = np.arange(N) / SR
def lp(x, fc, n=2):
    a = np.exp(-2 * np.pi * fc / SR)
    for _ in range(n): x = lfilter([1 - a], [1, -a], x)
    return x
def hp(x, fc): return x - lp(x, fc, 1)
def bp(x, lo, hi): return lp(hp(x, lo), hi)
def sm(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)
def seg_on(k0, k1): return sm(tA, cuts[k0], cuts[k0] + 0.05) * (1 - sm(tA, cuts[k1] - 0.05, cuts[k1]))
sfx = np.zeros(N)
grains = np.zeros(N)
for s in rng.uniform(0, DUR, int(DUR * 260)):
    j = int(s * SR); n = int(0.006 * SR); grains[j:j + n] += rng.standard_normal(min(n, N - j)) * np.exp(-np.arange(min(n, N - j)) / (0.0012 * SR))
sandsnd = bp(grains, 1800, 9000)
sfx += sandsnd * 0.10 * (seg_on(0, 2) + 0.5 * seg_on(2, 3))           # ぱらぱら
sfx += bp(rng.standard_normal(N), 300, 4000) * 0.10 * seg_on(4, 5) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * tA))   # ざあっ（砂あらし）
sfx += sandsnd * 0.05 * seg_on(5, 6)
for i in range(1, len(SEG)):           # 切り替えの短い風切り
    c = cuts[i]; u = np.clip(tA - (c - 0.12), 0, None)
    sfx += bp(rng.standard_normal(N), 400, 3000) * np.exp(-((tA - c) / 0.05) ** 2) * 0.12
# ほうき3回（さっ／ざざっ／きゅっ）・袋
for j, dt in enumerate((0.25, 0.75, 1.25)):
    c = cuts[7] + dt * (cuts[8] - cuts[7]) / 1.6
    sfx += bp(rng.standard_normal(N), 900, 6000) * np.exp(-((tA - c) / 0.06) ** 2) * (0.22 + 0.04 * j)
c = cuts[7] + 0.75 * (cuts[8] - cuts[7]); sfx += bp(rng.standard_normal(N), 2000, 8000) * np.exp(-np.clip(tA - c, 0, None) / 0.18) * (tA >= c) * 0.10 * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 31 * tA)))
# 低い持続音（不穏）：ゴールが解決するまで・解決で消える → 最後にもう一度
bed = (np.sin(2 * np.pi * 55 * tA) + 0.5 * np.sin(2 * np.pi * 82.4 * tA)) * 0.035 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.25 * tA))
bed *= sm(tA, 0.0, 0.5) * (1 - sm(tA, cuts[8], cuts[8] + 0.4)) + sm(tA, cuts[9] - 0.05, cuts[9] + 0.1) * 1.4
sfx += bed
# 最後の一撃（低い・ぞくっ）
c = cuts[9]; u = np.clip(tA - c, 0, None); on = tA >= c
sfx += (np.sin(2 * np.pi * (45 + 40 * np.exp(-u * 12)) * u) + 0.6 * np.sin(2 * np.pi * 2 * (45 + 40 * np.exp(-u * 12)) * u)) * np.exp(-u * 3.5) * on * 0.35
sfx += (np.sin(2 * np.pi * 740 * u) * np.sin(2 * np.pi * 777 * u)) * np.exp(-u * 2.5) * on * 0.03
room = lp(rng.standard_normal(N), 400) * 0.02 + 0.012 * np.sin(2 * np.pi * 50 * tA)
vm = np.clip(lp((np.abs(voice) > 0.01).astype(float), 5) * 3, 0, 1)
mix = voice * 1.0 + (sfx + room) * (1 - 0.5 * vm)
mix *= np.minimum(1, tA / 0.02) * np.minimum(1, (DUR - tA) / 0.2)
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.7
wav = OUT.replace(".mp4", ".wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([mix, mix], 1) * 32767).astype("<i2").tobytes())

# ---------------------------------------------------------------- 字幕：大きい白／黄（声の要点）・上にゴールと進捗（スマホの安全域・右のボタン列をさける）
def ts_(x): return "%d:%02d:%05.2f" % (x // 3600, (x % 3600) // 60, x % 60)
ev = []
for i, (txt, src, foc, mv, tel) in enumerate(SEG):
    a = starts[i]; b = cuts[i + 1]
    tl = tel.replace("{Y}", "\\N{\\c&H20E0FF&}")
    pos = "\\an8\\pos(540,330)" if i == len(SEG) - 1 else ""          # 最後：さかさまの顔を隠さないよう上に
    ev.append("Dialogue: 3,%s,%s,big,,0,0,0,,{%s\\fscx120\\fscy120\\t(0,110,\\fscx100\\fscy100)}%s" % (ts_(a), ts_(b), pos, tl))
# ゴール（0秒から）と進捗（カウンターの砂）
prev = None
for f in range(NF):
    tt = f / FPS; v = sand_at(tt)
    if tt >= cuts[9]: goal = "{\\c&H4060FF&}…まだ終わっていない"
    elif tt >= cuts[8]: goal = "{\\c&H80FF80&}ゴール達成：砂ゼロ"
    else: goal = "ゴール：この砂を止められるか"
    col = "&HFFFFFF&" if v < 1.0 else "&H4060FF&"
    if v == 0.0 and tt >= cuts[8]: col = "&H80FF80&"
    line = "{\\fs46}%s\\N{\\fs40\\c&HC8C8C8&}カウンターの砂 {\\c%s}%.1fkg" % (goal, col, v)
    ev.append("Dialogue: 4,%s,%s,hud,,0,0,0,,%s" % (ts_(tt), ts_(tt + 1 / FPS), line))
ev.append("Dialogue: 4,%s,%s,tag,,0,0,0,,{\\fad(150,0)}深夜2時のコンビニ ―異形接客マニュアル―" % (ts_(DUR - 1.3), ts_(DUR)))
ass = OUT.replace(".mp4", ".ass")
open(ass, "w", encoding="utf-8").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 2
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: big,IPAPGothic,92,&H00FFFFFF,&H00FFFFFF,&H00000000,&H80000000,-1,0,0,0,100,100,2,0,1,8,4,2,90,150,400,1
Style: hud,IPAPGothic,46,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,3,10,0,8,90,150,150,1
Style: tag,IPAPGothic,40,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,3,8,0,8,90,150,580,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 書き出し（一時ファイル → os.replace）
COMP = "acompressor=threshold=0.08:ratio=3:attack=5:release=150:knee=4,"
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", COMP + "loudnorm=I=-15:TP=-2.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
ms = json.loads(re.findall(r"\{[^{}]*\}", r.stderr)[-1])
af = COMP + ("loudnorm=I=-15:TP=-3.0:LRA=11:linear=true:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s,"
             "aresample=192000,alimiter=limit=0.70:level=false,aresample=48000") % (ms["input_i"], ms["input_tp"], ms["input_lra"], ms["input_thresh"], ms["target_offset"])
tmp = OUT + ".tmp.mp4"
p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "bgr24", "-s", "%dx%d" % (W, H), "-r", str(FPS), "-i", "-", "-i", wav,
                      "-vf", "ass=%s" % ass, "-af", af, "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium",
                      "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % DUR, "-movflags", "+faststart", tmp], stdin=subprocess.PIPE)
for im in frames(): p.stdin.write(im.tobytes())
p.stdin.close(); p.wait(); os.replace(tmp, OUT)
json.dump({"duration": DUR, "voice_starts": [round(s, 2) for s in starts], "cuts": [round(c, 2) for c in cuts],
           "lines": [s[0] for s in SEG], "src_ranges": [s[1] for s in SEG], "speaker": SPK, "speed": SPEED},
          open(OUT.replace(".mp4", "_timeline.json"), "w"), ensure_ascii=False, indent=1)
print("wrote", OUT)
