"""
make_game_audio.py ― 『深夜2時の夜勤』（ブラウザゲーム）の音をつくる
  BGM（つなぎ目なしでループ）・効果音は numpy で自作合成（著作権の心配なし）
  声は AivisSpeech（127.0.0.1:10101）で、アニメと同じ声・同じ設定（レイ＝まお、シン＝M1）
  出力：docs/snd/*.mp3
"""
import io, json, os, subprocess, sys, urllib.parse, urllib.request
import numpy as np
from scipy.io import wavfile
from scipy.signal import butter, sosfilt

SR = 44100
OUT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "docs", "snd")
rng = np.random.RandomState(7)

def tt(sec): return np.arange(int(sec * SR)) / SR
def noise(sec): return rng.uniform(-1, 1, int(sec * SR))
def filt(x, kind, fc): return sosfilt(butter(2, fc, kind, fs=SR, output="sos"), x)
def lp(x, fc): return filt(x, "low", fc)
def hp(x, fc): return filt(x, "high", fc)
def bp(x, lo, hi): return filt(x, "band", [lo, hi])
def nf(name):
    names = {"C": -9, "C#": -8, "D": -7, "D#": -6, "E": -5, "F": -4, "F#": -3, "G": -2, "G#": -1, "A": 0, "A#": 1, "B": 2}
    return 440.0 * 2 ** ((names[name[:-1]] + (int(name[-1]) - 4) * 12) / 12)

def epiano(f, sec=1.8, vel=1.0):
    """エレピ（深夜の店内放送っぽい、やわらかい音）"""
    t = tt(sec)
    s = np.sin(2 * np.pi * f * t + 0.6 * np.exp(-t * 6) * np.sin(2 * np.pi * f * 2 * t)) * np.exp(-t * 1.6)
    s += 0.25 * np.sin(2 * np.pi * f * 4 * t) * np.exp(-t * 9)
    return s * vel * np.minimum(1, t / 0.005)
def pad(fs, sec):
    t = tt(sec); vib = 1 + 0.003 * np.sin(2 * np.pi * 4.8 * t)
    s = sum(np.sign(np.sin(2 * np.pi * f * (1 + d) * vib * t)) * 0.3 + np.sin(2 * np.pi * f * (1 + d) * t) for f in fs for d in (-0.004, 0.004))
    return lp(s / (2 * len(fs)), 900) * np.minimum(1, t / 0.8) * np.minimum(1, (sec - t) / 0.8)
def kick(): t = tt(0.3); return np.sin(2 * np.pi * np.cumsum(45 + 70 * np.exp(-t / 0.04)) / SR) * np.exp(-t / 0.09)
def hat(): return hp(noise(0.06), 7000) * np.exp(-tt(0.06) / 0.012)
def tone(f, sec, tau): t = tt(sec); return np.sin(2 * np.pi * f * t) * np.exp(-t / tau) * np.minimum(1, t / 0.003)

def put(buf, sig, t, g=1.0, wrap=False):
    i = int(t * SR); n = len(sig)
    if wrap:
        idx = (np.arange(n) + i) % len(buf); np.add.at(buf, idx, sig * g)
    else:
        j = min(len(buf), i + n); buf[i:j] += sig[: j - i] * g

def bgm():
    """深夜2時の店内BGM：ゆるいエレピ＋パッド＋小さいビート＋冷蔵庫のうなり。ちょっとだけ不安な和音（ループ 8小節）"""
    bpm = 78; beat = 60 / bpm; bar = beat * 4; L = bar * 8
    buf = np.zeros(int(L * SR))
    prog = [("A2", ["C4", "E4", "G4", "B4"]), ("F2", ["A3", "C4", "E4", "G4"]), ("D3", ["F3", "A3", "C4", "E4"]), ("E2", ["G#3", "B3", "D4", "F4"])] * 2
    mel = [["E5", None, "D5", "C5"], ["A4", None, None, "C5"], ["D5", "E5", None, "C5"], ["B4", None, "G#4", None],
           ["E5", None, "G5", "E5"], ["F5", None, "E5", "C5"], ["D5", None, "C5", "A4"], ["B4", None, None, None]]
    for b, (lo, ch) in enumerate(prog):
        t0 = b * bar
        put(buf, pad([nf(n) for n in ch], bar + 0.9), t0, 0.07, wrap=True)
        put(buf, epiano(nf(lo), 2.4, 0.9), t0, 0.16, wrap=True)
        put(buf, epiano(nf(lo), 1.6, 0.6), t0 + beat * 2.5, 0.10, wrap=True)
        for k in range(4):
            put(buf, kick(), t0 + k * beat, 0.10 if k % 2 == 0 else 0.0, wrap=True)
            put(buf, hat(), t0 + k * beat + beat / 2, 0.05, wrap=True)
            n = mel[b][k]
            if n: put(buf, epiano(nf(n), 1.6, 0.8), t0 + k * beat, 0.11, wrap=True)
    t = tt(L)
    buf += lp(noise(L), 120) * 0.05 + 0.012 * np.sin(2 * np.pi * 50 * t)       # 冷蔵庫のうなり
    return buf

def chime():
    """入店チャイム（自作の2音：ぴん・ぽーん）"""
    buf = np.zeros(int(2.2 * SR))
    for t0, f in ((0.0, nf("E5")), (0.55, nf("C5"))):
        put(buf, tone(f, 1.6, 0.5) + 0.3 * tone(f * 2.01, 1.6, 0.25) + 0.12 * tone(f * 3.98, 1.6, 0.12), t0, 0.5)
    return buf
def ok():
    buf = np.zeros(int(1.0 * SR))
    for i, n in enumerate(["C5", "E5", "G5", "C6"]): put(buf, epiano(nf(n), 0.8), i * 0.09, 0.35)
    return buf
def ng():
    t = tt(0.7); f = 220 * (1 - 0.35 * t)
    return lp(np.sign(np.sin(2 * np.pi * np.cumsum(f) / SR)), 1800) * np.exp(-t / 0.25) * 0.4
def printer():
    sec = 1.6; t = tt(sec)
    return bp(noise(sec), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * t))) * 0.4 * np.minimum(1, (sec - t) / 0.05) * np.minimum(1, t / 0.02)
def reveal():
    """異変の答え合わせ（ひくい、ずーん）"""
    t = tt(1.4)
    return (np.sin(2 * np.pi * np.cumsum(70 * np.exp(-t / 1.2)) / SR) * 0.6 + lp(noise(1.4), 300) * 0.3) * np.exp(-t / 0.5) * 0.7

# ---------------------------------------------------------------- 声（AivisSpeech）
VV = "http://127.0.0.1:10101"
CAST = {"rei": (888753763, -0.03, 1.05, 0.7), "shin": (2051283137, 0.0, 1.3, 1.4)}
LINES = {
    "v_intro": ("rei", "今夜から、店内の見回りを、お願いします。"),
    "v_good": ("rei", "よく、見てますね。"),
    "v_ok": ("rei", "問題ありません。次の夜です。"),
    "v_retry": ("rei", "一晩目から、やりなおしです。"),
    "v_end": ("rei", "おつかれさまでした。また、深夜二時に。"),
    "v_miss": ("shin", "ええっ！見のがしてました！"),
    "v_none": ("shin", "なにも、なかったのに！"),
}
def call(path, params, body=None):
    op = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    req = urllib.request.Request(VV + path + "?" + urllib.parse.urlencode(params), method="POST",
                                 data=None if body is None else json.dumps(body).encode(), headers={"Content-Type": "application/json"})
    return op.open(req, timeout=120).read()
def voice(who, text):
    sid, pitch, spd, inton = CAST[who]
    q = json.loads(call("/audio_query", {"text": text, "speaker": sid}))
    q.update(speedScale=spd, pitchScale=pitch, intonationScale=inton, volumeScale=1.0, prePhonemeLength=0.03,
             postPhonemeLength=0.12, outputSamplingRate=SR, outputStereo=False)
    _, x = wavfile.read(io.BytesIO(call("/synthesis", {"speaker": sid}, q)))
    x = np.asarray(x, dtype=np.float64) / 32768.0
    return x / max(1e-6, np.abs(x).max()) * 0.9

def save(name, x, peak=0.9):
    x = np.asarray(x, dtype=np.float64); m = np.abs(x).max()
    if m > peak: x = x * peak / m
    os.makedirs(OUT, exist_ok=True)
    wav = os.path.join(OUT, name + ".wav")
    wavfile.write(wav, SR, (x * 32767).astype(np.int16))
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", wav, "-ac", "1", "-b:a", "96k", os.path.join(OUT, name + ".mp3")], check=True)
    os.remove(wav)
    print(name, f"{len(x) / SR:.2f}s")

if __name__ == "__main__":
    save("bgm", bgm(), 0.7)
    save("chime", chime()); save("ok", ok()); save("ng", ng()); save("printer", printer(), 0.6); save("reveal", reveal())
    save("tap", tone(1100, 0.09, 0.02) * 0.6)
    if "--no-voice" not in sys.argv:
        for k, (who, text) in LINES.items(): save(k, voice(who, text))
