"""深夜2時のコンビニ：シリーズ共通のブランド部品。
決め台詞「深夜は、よくあること」の音の型（全話共通）
  1) 台詞の0.5秒前に BGM と効果音をすっと消す（音が消える＝「来るぞ」の合図）
  2) 無音のあいだ、蛍光灯のかすかなジー音だけ残す（深夜のコンビニの空気）
  3) 台詞のあと、レジの「ピッ」を1回（＝お会計完了＝今日の怪異は処理済み）
使い方（make_reel_kbN.py の render_mp4 で、効果音を作ったあと・声と混ぜる前に）:
    import kb_brand
    R.MIX = kb_brand.tagline(R.MIX, SR, t_start, t_end)
"""
import numpy as np

CANON = "深夜は、よくあること"
CANON_SUB = "深夜は、\\Nよくあること。"   # 字幕は句点つき（2027-01-01 22時 ユーザー指定・第46話から）
CANON_KANA = "しんやは、よくあること"

def find(lines):
    """台詞リストから決め台詞（最後の1つ）を返す。なければ None。"""
    hit = [l for l in lines if "よくあること" in l[2]]
    return hit[-1] if hit else None

def _hum(sec, sr):
    t = np.arange(int(sec * sr)) / sr
    s = 0.6 * np.sin(2 * np.pi * 100 * t) + 0.3 * np.sin(2 * np.pi * 200 * t) + 0.15 * np.sin(2 * np.pi * 300 * t)
    s *= 1 + 0.15 * np.sin(2 * np.pi * 0.7 * t)
    return s

def _pi(sr):
    t = np.arange(int(0.11 * sr)) / sr
    env = np.minimum(1, t / 0.004) * np.exp(-t / 0.09)
    return (np.sin(2 * np.pi * 2093 * t) * 0.7 + np.sin(2 * np.pi * 4186 * t) * 0.15) * env

def tagline(mix, sr, t0, t1, fade=0.3, lead=0.5, hum_gain=0.015, pi_gain=0.22):
    """mix: (n,2) の効果音・BGM。t0/t1: 決め台詞の開始・終了秒。"""
    n = len(mix); a = int(max(0, t0 - lead - fade) * sr); b = int(max(0, t0 - lead) * sr)
    g = np.ones(n)
    if b > a: g[a:b] = np.linspace(1, 0, b - a)
    g[b:] = 0
    out = mix * g[:, None]
    h = _hum(max(0.1, n / sr - (t0 - lead)), sr) * hum_gain
    h[: int(0.2 * sr)] *= np.linspace(0, 1, int(0.2 * sr))
    seg = out[b:b + len(h)]; seg += h[: len(seg), None]
    p = _pi(sr) * pi_gain; o = int((t1 + 0.15) * sr)
    seg = out[o:o + len(p)]; seg += p[: len(seg), None]
    return out
