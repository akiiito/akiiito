"""
make_rpov1.py ― リアルPOV実験 第1案の仕上げ（音の合成・拡大・字幕・MP4）
  音はすべてこのスクリプトで合成（外部の音・音楽は使わない）。大きな音・耳を痛める高音・点滅はなし。
  python make_rpov1.py [--out rpov1_test.mp4]
"""
import os, sys, subprocess, wave
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else "rpov1_test.mp4"
SR = 48000; DUR = 12.0; N = int(SR * DUR)
rng = np.random.default_rng(3)
t = np.arange(N) / SR

def lp(x, fc):   # 1次のローパス（くり返して、なめらかに）
    a = np.exp(-2 * np.pi * fc / SR); y = np.empty_like(x); s = 0.0
    for _ in range(2):
        for i in range(len(x)): s = a * s + (1 - a) * x[i]; y[i] = s
        x = y.copy()
    return y
def env(a, b, rise, fall):   # a〜b 秒のあいだ、立ち上がり rise・減衰 fall
    e = np.zeros(N); i0, i1 = int(a * SR), int(b * SR)
    seg = np.arange(i1 - i0) / SR
    e[i0:i1] = np.minimum(1, seg / max(rise, 1e-3)) * np.exp(-np.maximum(0, seg - rise) / fall)
    return e
def sm(x, a, b): return np.clip((x - a) / (b - a), 0, 1) ** 2 * (3 - 2 * np.clip((x - a) / (b - a), 0, 1))

# 店の空気：冷蔵庫のうなり（低い）＋蛍光灯のかすかなジー＋空調のノイズ
hum = 0.05 * np.sin(2 * np.pi * 50 * t) + 0.025 * np.sin(2 * np.pi * 100 * t + 0.3) + 0.006 * np.sin(2 * np.pi * 150 * t)
buzz = 0.004 * np.sign(np.sin(2 * np.pi * 120 * t)) * (0.6 + 0.4 * np.sin(2 * np.pi * 0.3 * t))
air = lp(rng.standard_normal(N) * 0.08, 900)
room = hum + buzz + air
# 止まった瞬間、店の音がすっと引く（耳が詰まる感じ）→ 解放で戻る
duck = 1 - 0.85 * sm(t, 5.55, 5.7) + 0.85 * sm(t, 9.8, 10.8)
room *= duck
# ぐん、ぐん、ぐん：低いうなりの押し寄せ（だんだん強く・短く）
push = np.zeros(N)
for a, d, g in ((2.0, 1.2, 0.35), (3.8, 0.85, 0.55), (5.05, 0.55, 0.8)):
    e = env(a, min(DUR, a + d + 1.2), d * 0.35, d * 0.6)
    f0 = 38 + 10 * g
    push += g * e * (np.sin(2 * np.pi * f0 * t) * 0.6 + lp(rng.standard_normal(N), 180) * 2.2)
    push += g * 0.7 * env(a + d * 0.9, min(DUR, a + d + 0.6), 0.01, 0.18) * np.sin(2 * np.pi * 32 * t)   # 段の終わりの重い止まり
# ガラスが、みしっ（止まった直後・小さく）
creak = 0.12 * env(5.66, 6.2, 0.005, 0.09) * lp(rng.standard_normal(N), 2500) * (1 + 0.5 * np.sin(2 * np.pi * 7 * t))
# 息（ガラスがくもる）：低くて長いノイズ
breath = 0.5 * (sm(t, 7.9, 8.5) * (1 - sm(t, 8.6, 9.6))) * lp(rng.standard_normal(N), 350)
# 自分の心臓（ピークのあいだだけ、かすかに）
heart = np.zeros(N)
for b in np.arange(6.1, 9.9, 0.72):
    heart += 0.25 * env(b, b + 0.3, 0.01, 0.06) * np.sin(2 * np.pi * 45 * t) + 0.15 * env(b + 0.2, b + 0.5, 0.01, 0.06) * np.sin(2 * np.pi * 42 * t)
mix = room + push + creak + breath + heart
mix *= np.minimum(1, t / 0.15) * np.minimum(1, (DUR - t) / 0.4)
mix = mix / (np.max(np.abs(mix)) + 1e-9) * 0.6
st = np.stack([mix, mix], 1)
wav = os.path.join(HERE, "rpov1_audio.wav")
with wave.open(wav, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((st * 32767).astype("<i2").tobytes())

# 字幕（ASS）：決め台詞は最後の静かな解放で。試作の透かし
ass = os.path.join(HERE, "rpov1_ui.ass")
open(ass, "w", encoding="utf-8").write("""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: tag,IPAPGothic,64,&H00FFFFFF,&H00FFFFFF,&H00202020,&H80000000,0,0,0,0,100,100,2,0,1,4,2,2,40,40,260,1
Style: wm,IPAPGothic,40,&H900000FF,&H900000FF,&H90FFFFFF,&H00000000,1,0,0,0,100,100,0,0,1,2,0,9,30,30,40,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
Dialogue: 0,0:00:10.80,0:00:12.00,tag,,0,0,0,,{\\fad(400,0)}深夜は、よくあること。
Dialogue: 1,0:00:00.00,0:00:12.00,wm,,0,0,0,,試作・非公開
""")
src = os.path.join(HERE, "frames_RPOV1", "%04d.png")
vf = ("scale=1080:1920:flags=lanczos,noise=alls=5:allf=t,vignette=PI/5,"
      "ass=%s" % ass)
cmd = ["ffmpeg", "-v", "error", "-y", "-framerate", "24", "-i", src, "-i", wav, "-vf", vf,
       "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "medium", "-c:a", "aac", "-b:a", "192k", "-ar", "48000",
       "-shortest", "-movflags", "+faststart", os.path.join(HERE, OUT)]
subprocess.run(cmd, check=True); print("wrote", OUT)
