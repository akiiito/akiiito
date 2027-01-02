"""
make_rpov2.py ― リアルPOV v2 の仕上げ（音の合成・字幕・MP4）。非公開の試作：出力は rpov2_private/（公開リポジトリに載せない）
  音はすべてこのスクリプトで合成（外部の音・音楽なし）。急な音量の上げ・耳を痛める高音・点滅なし。
  director_brief：店内の冷蔵庫・換気音 → 低い短い押し寄せ（3段）→ 一瞬の引き → 環境音の回復。
  python make_rpov2.py --frames frames_test --t0 2.5 --out rpov2_motiontest.mp4
  python make_rpov2.py --frames frames_full --out rpov2_full.mp4
"""
import os, sys, subprocess, wave
import numpy as np
from scipy.signal import lfilter

HERE = os.path.dirname(os.path.abspath(__file__)); P = os.path.join(HERE, "rpov2_private")
def arg(k, d=None): return sys.argv[sys.argv.index(k) + 1] if k in sys.argv else d
FR = os.path.join(P, arg("--frames", "frames_full")); T0 = float(arg("--t0", "0")); OUT = os.path.join(P, arg("--out", "rpov2_full.mp4"))
SR = 48000; DUR = 12.0; N = int(SR * DUR)
rng = np.random.default_rng(5); t = np.arange(N) / SR
def lp(x, fc, n=2):
    a = np.exp(-2 * np.pi * fc / SR)
    for _ in range(n): x = lfilter([1 - a], [1, -a], x)
    return x
def env(a, b, rise, fall):
    e = np.zeros(N); i0, i1 = int(a * SR), min(N, int(b * SR)); seg = np.arange(i1 - i0) / SR
    e[i0:i1] = np.minimum(1, seg / max(rise, 1e-3)) * np.exp(-np.maximum(0, seg - rise) / fall); return e
def sm(x, a, b): u = np.clip((x - a) / (b - a), 0, 1); return u * u * (3 - 2 * u)

# 店の空気：冷蔵庫のコンプレッサー（低いうなり）・換気（ノイズ）・蛍光灯（かすか）・外の雨（やわらかいノイズ）
hum = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.022 * np.sin(2 * np.pi * 100 * t + 0.3) + 0.006 * np.sin(2 * np.pi * 150 * t)
vent = lp(rng.standard_normal(N) * 0.09, 700)
buzz = 0.003 * np.sign(np.sin(2 * np.pi * 120 * t))
rain = lp(rng.standard_normal(N) * 0.05, 3000) - lp(rng.standard_normal(N) * 0.05, 300)
room = hum + vent + buzz + rain * 0.8
# 一瞬の引き（止まった瞬間、耳が詰まる）→ 解放で環境音が戻る
duck = 1 - 0.8 * sm(t, 4.62, 4.75) + 0.8 * sm(t, 9.0, 10.2)
# 最後の接近の直前：一瞬、音を引く（3.86〜4.08）
pre = 1 - 0.75 * sm(t, 3.86, 3.93) * (1 - sm(t, 4.02, 4.1))
duck = duck * pre
room *= duck
# 3段の押し寄せ：低く短い。段ごとに強く・短く（加速）。音量の急な上げはしない
push = np.zeros(N)
for a, b, g in ((1.1, 2.4, 0.3), (2.9, 3.8, 0.5), (4.1, 4.7, 0.8)):
    d = b - a
    e = env(a, b + 0.5, d * 0.7, d * 0.35)
    push += g * e * (np.sin(2 * np.pi * (34 + 12 * g) * t) * 0.55 + lp(rng.standard_normal(N), 160) * 2.0)
    push += g * 0.6 * env(b - 0.04, b + 0.5, 0.01, 0.14) * np.sin(2 * np.pi * 30 * t)     # 段の終わりの、重い止まり
creak = 0.1 * env(4.76, 5.3, 0.005, 0.08) * lp(rng.standard_normal(N), 2200)              # ガラスが、みしっ
breath = 0.45 * (sm(t, 7.0, 7.5) * (1 - sm(t, 7.6, 8.8))) * lp(rng.standard_normal(N), 320)   # 息
heart = np.zeros(N)
for bt in np.arange(5.2, 9.0, 0.74):
    heart += 0.22 * env(bt, bt + 0.3, 0.01, 0.06) * np.sin(2 * np.pi * 45 * t) + 0.13 * env(bt + 0.2, bt + 0.5, 0.01, 0.06) * np.sin(2 * np.pi * 42 * t)
recoil = 0.35 * env(4.7, 5.2, 0.005, 0.09) * np.sin(2 * np.pi * 27 * t) * np.cos(2 * np.pi * 3 * t)   # 停止の小さい反動
push *= np.where((t > 3.86) & (t < 4.1), pre, 1.0)
mix = room + push + creak + breath + heart + recoil
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.6
nfr = len([f for f in os.listdir(FR) if f.endswith(".png") and not f.endswith(".tmp.png")])
i0 = int(T0 * SR); i1 = min(N, i0 + int(nfr / 24 * SR)); seg = mix[i0:i1].copy()
fade = int(0.08 * SR); seg[:fade] *= np.linspace(0, 1, fade); seg[-fade:] *= np.linspace(1, 0, fade)
wav = OUT.replace(".mp4", ".wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((np.stack([seg, seg], 1) * 32767).astype("<i2").tobytes())

ass = OUT.replace(".mp4", ".ass")
tag = ""
if T0 + nfr / 24 > 10.8:
    st = max(0, 10.8 - T0)
    tag = "Dialogue: 0,0:00:%05.2f,0:00:%05.2f,tag,,0,0,0,,{\\fad(400,0)}深夜は、よくあること。\n" % (st, nfr / 24)
open(ass, "w", encoding="utf-8").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: tag,IPAPGothic,64,&H00FFFFFF,&H00FFFFFF,&H00202020,&H80000000,0,0,0,0,100,100,2,0,1,4,2,2,40,40,260,1
Style: wm,IPAPGothic,36,&H900000FF,&H900000FF,&H90FFFFFF,&H00000000,1,0,0,0,100,100,0,0,1,2,0,9,30,30,40,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
""" + tag + "Dialogue: 1,0:00:00.00,0:00:%05.2f,wm,,0,0,0,,試作・非公開\n" % (nfr / 24))
vf = "scale=1080:1920:flags=lanczos,ass=%s" % ass
import json, re
COMP = "acompressor=threshold=0.06:ratio=5:attack=4:release=160:knee=4,"   # 低い押し寄せの山をならす（大音量にしない）
r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", COMP + "loudnorm=I=-16:TP=-2.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True)
ms = json.loads(re.findall(r"\{[^{}]*\}", r.stderr)[-1])
af = COMP + ("loudnorm=I=-16:TP=-2.5:LRA=11:linear=true:measured_I=%s:measured_TP=%s:measured_LRA=%s:measured_thresh=%s:offset=%s,"
      "aresample=192000,alimiter=limit=0.75:level=false,aresample=48000") % (ms["input_i"], ms["input_tp"], ms["input_lra"], ms["input_thresh"], ms["target_offset"])
subprocess.run(["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", os.path.join(FR, "%04d.png"), "-i", wav, "-vf", vf, "-af", af,
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "17", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
                "-shortest", "-movflags", "+faststart", OUT], check=True)
print("wrote", OUT, nfr, "frames")
