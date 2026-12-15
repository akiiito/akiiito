"""
patch_kb35_winners.py ― 第35話の「当てた人」に、あとから分かった人を足す（描画し直さずに、完成動画の答えのカードだけ描き直す）
  2026-12-15 ユーザー確認：YouTube の第34話に kkeeiikkoo840296「わかったぞ！ 狼男！」→ 3人目。
  2026-12-16 ユーザー確認：YouTube の第34話に su-mamaandyuzu「狼男かな？」→ 4人目（2人ずつ2行）。
  コンテナが新しくなってフレーム・Blender・声のエンジンが無いので、kb_ep35.mp4 の上に、不透明のカード（同じ位置・同じ文字）を重ねる。
  重ねるのは名前が出る 2.3秒から、カードが消える 6.25秒まで（make_reel_kb35.py の A0+0.7〜A1。止め1.6秒こみの時刻）。音はそのまま。
"""
import os, subprocess, shutil, re
class R:   # make_reel から字幕の頭と時刻の書き方だけ借りる（scipy が無くても動くよう、import しない）
    _src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "make_reel.py"), encoding="utf-8").read()
    ASS_HEAD = re.search(r'ASS_HEAD = """(.*?)"""', _src, re.S).group(1)
    FONT = re.search(r'^FONT = "(.*?)"', _src, re.M).group(1)
    @staticmethod
    def ts(s):
        cs = int(round(s * 100)); return "%d:%02d:%02d.%02d" % (cs // 360000, cs // 6000 % 60, cs // 100 % 60, cs % 100)
HERE = os.path.dirname(os.path.abspath(__file__))
NAMES = ["コマッピー", "emu._.0503", "kkeeiikkoo840296", "su-mamaandyuzu"]
T0, T1 = 2.3, 6.25
STY = "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\nStyle: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
ev = []
def E(t0, t1, st, txt, layer): ev.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (layer, R.ts(t0), R.ts(t1), st, txt))
def T(x, y, fs, col, txt, t0, ex="", bord=5, oc="&H000000&"):
    E(t0, T1, "count", r"{\an5\pos(%d,%d)\fs%d\c%s\3c%s\bord%d%s}%s" % (x, y, fs, col, oc, bord, ex, txt), 15)
pop = r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)"
E(T0, T1, "shape", r"{\an7\pos(0,0)\p1\1c&H000000&\1a&H00&\bord0\shad0}m 30 60 l 690 60 l 690 340 l 30 340{\p0}", 14)
T(360, 108, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", T0, "", 3)
T(360, 175, 64, "&H90C0E0&", "狼男", T0, "", 6, "&H203050&")
T(360, 238, 28, "&HFFFFFF&", "当てた人：" + "・".join(NAMES[:2]), T0, pop, 4)
T(360, 280, 28, "&HFFFFFF&", "・".join(NAMES[2:]), T0, pop, 4)
T(360, 318, 24, "&HC0C0C0&", "おめでとうございます", T0 + 0.3, r"\fad(150,0)", 2)
head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
open(os.path.join(HERE, "kb35_patch.ass"), "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")
src = os.path.join(HERE, "kb_ep35_v1.mp4")
if not os.path.exists(src): shutil.copy(os.path.join(HERE, "kb_ep35.mp4"), src)
subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", src, "-vf", "ass=kb35_patch.ass", "-map", "0:v", "-map", "0:a",
                "-c:v", "libx264", "-pix_fmt", "yuv420p", "-crf", "16", "-preset", "slow", "-maxrate", "16M", "-bufsize", "32M",
                "-c:a", "copy", "-movflags", "+faststart", "kb_ep35.mp4"], check=True, cwd=HERE)
print("wrote kb_ep35.mp4")
