"""
make_kb_game_promo.py ― 本編とは別のMP4：実在のブラウザゲーム『深夜2時の夜勤』の告知パーツ（約9秒・1080x1920）
  素材はすべて実物：公開中の https://henna-sekai.github.io/2am-konbini/ を game/record_game_promo.js で1コマずつ撮った画面（kb_game_promo_src.mp4）と、
  ゲーム本体の音（2am-konbini/snd：bgm・レイの声 v_intro / v_good・tap・ok・chime）。説明の文字は、ゲームに実在する機能だけ。
  python3 make_kb_game_promo.py [出力名] [--frames=撮ったコマのフォルダ] [--quiz（参加型）]   既定：kb_game_promo.mp4（話ごとに kb_epNN_game.mp4 を指定）
"""
import os, sys, subprocess, json
HERE = os.path.dirname(os.path.abspath(__file__))
SRC = os.path.join(HERE, "kb_game_promo_src.mp4")       # 撮ったコマを、表示秒数どおりにつないだもの（1080x1920・30fps）
SRCJ = os.path.join(HERE, "kb_game_promo_src.json")      # 場面ごとの時刻
SND = "/home/user/2am-konbini/snd"
args = [x for x in sys.argv[1:] if not x.startswith("--")]
OUT = os.path.join(HERE, args[0] if args else "kb_game_promo.mp4")
FR = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--frames=")), None)
if FR:   # game/record_game_promo.js のコマ → 素材のMP4
    tl = json.load(open(os.path.join(FR, "timeline.json")))
    with open(os.path.join(FR, "concat.txt"), "w") as f:
        for x in tl: f.write("file '%s'\nduration %.4f\n" % (os.path.join(FR, x["f"]), x["dur"]))
        f.write("file '%s'\n" % os.path.join(FR, tl[-1]["f"]))
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "concat", "-safe", "0", "-i", os.path.join(FR, "concat.txt"), "-vf", "fps=30,format=yuv420p",
                    "-c:v", "libx264", "-crf", "14", "-preset", "slow", SRC], check=True)
    rng = {}; t = 0.0
    for x in tl:
        r = rng.setdefault(x["tag"], [t, t]); t += x["dur"]; r[1] = t
    json.dump(rng, open(SRCJ, "w"), ensure_ascii=False)
RNG = json.load(open(SRCJ))
CAPS = {"title": "レイに、店の見回りをたのまれる", "walk": "店を歩いて、いつもとちがう所をさがす",
        "tap": "「異常あり」で、レイに報告", "clear": "「異常あり」で、レイに報告", "result": "最後に、あなたを店のキャラでたとえます"}
VID_END = max(b for a, b in RNG.values())
T = [(RNG[k][0], RNG[k][1], CAPS[k]) for k in ("title", "walk")] + [(RNG["tap"][0], RNG["clear"][1], CAPS["tap"]), (RNG["result"][0], RNG["result"][1], CAPS["result"])]
CTA = next((x.split("=", 1)[1] for x in sys.argv[1:] if x.startswith("--cta=")), "▶ プロフィールのリンクから")   # 最後のカードの入口の文（TikTok 版は「ブラウザで遊べます」）
ASSN = "kb_game_promo.ass" if CTA == "▶ プロフィールのリンクから" else os.path.splitext(os.path.basename(OUT))[0] + ".ass"   # 既定の版の字幕ファイルを上書きしない
QUIZ = "--quiz" in sys.argv   # 参加型（2026-12-30 14:37 本人方針⑤）：異変の映る所で止めて「あなたなら、この異変に気づく？」→ 答え
QZ = 0.8 if QUIZ else 0.0      # 歩き終わり（異変が大きく映るコマ）で止める秒数
WE = RNG["walk"][1]
def sh(t): return t + (QZ if t >= WE - 1e-6 else 0.0)
if QUIZ: T = [(sh(a), b + (QZ if b > WE + 1e-6 else 0.0), c) for a, b, c in T]   # 歩く場面の終わり＝止める前
END_HOLD = 1.5 if QUIZ else 1.7
G1 = sh(VID_END); END = G1 + END_HOLD
FONT = "IPAPGothic"
def ts(x):
    x = max(0.0, x); return "%d:%02d:%05.2f" % (int(x // 3600), int(x % 3600 // 60), x % 60)
ass = ["[Script Info]", "ScriptType: v4.00+", "PlayResX: 1080", "PlayResY: 1920", "WrapStyle: 2", "",
       "[V4+ Styles]",
       "Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding",
       "Style: t,%s,60,&H00FFFFFF,&H00FFFFFF,&H00101010,&H00000000,-1,0,0,0,100,100,0,0,1,6,0,5,10,10,0,1" % FONT,
       "Style: s,%s,20,&H00000000,&H00000000,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1" % FONT, "",
       "[Events]", "Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text"]
def E(a, b, txt, lay=5, st="t"): ass.append("Dialogue: %d,%s,%s,%s,,0,0,0,,%s" % (lay, ts(a), ts(b), st, txt))
def T_(x, y, fs, col, txt, a, b, lay=5, extra="", bord=6):
    E(a, b, r"{\an5\pos(%d,%d)\fs%d\c%s\bord%d%s}%s" % (x, y, fs, col, bord, extra, txt), lay)
def box(x0, y0, x1, y1, col, alpha, a, b, lay=2, extra=""):
    E(a, b, r"{\an7\pos(0,0)\p1\c%s\alpha%s\bord0%s}m %d %d l %d %d l %d %d l %d %d" % (col, alpha, extra, x0, y0, x1, y0, x1, y1, x0, y1), lay, "s")
pop = r"\fscx70\fscy70\t(0,120,\fscx100\fscy100)"
if not QUIZ:
    # 上：見出し（ずっと）
    T_(540, 78, 66, "&H30E0FF&", "この店、実は遊べます", 0.0, G1, 6, pop)
    T_(540, 152, 36, "&HFFFFFF&", "ブラウザゲーム『深夜2時の夜勤』", 0.05, G1, 6, "", 4)
    # 下：いま映っているものの説明（実在の機能だけ）
    for a, b, cap in T:
        T_(540, 1838, 44, "&HFFFFFF&", cap, a + 0.02, b, 6, r"\fad(60,60)", 5)
else:
    # 参加型：上の帯は1カット1メッセージ（タイトル → 問い → 答え → キャラでたとえる）
    (t0, t1, _), (w0, w1, _), (k0, k1, _), (r0, r1, _) = T
    T_(540, 78, 66, "&H30E0FF&", "この店、実は遊べます", 0.0, t1, 6, pop)
    T_(540, 152, 36, "&HFFFFFF&", "ブラウザゲーム『深夜2時の夜勤』", 0.05, t1, 6, "", 4)
    T_(540, 70, 52, "&HFFFFFF&", "あなたなら、", w0, w1 + QZ, 6, pop, 5)
    T_(540, 145, 64, "&H30E0FF&", "この異変に気づく？", w0 + 0.1, w1 + QZ, 6, pop, 6)
    T_(540, 1838, 44, "&HFFFFFF&", "いつもの店と、ちがう所は？", w0 + 0.02, w1, 6, r"\fad(60,60)", 5)
    for k, n in enumerate(("3", "2", "1")):   # 止めたあいだの、考える時間
        T_(540, 1000, 220, "&H30E0FF&", n, w1 + QZ * k / 3, w1 + QZ * (k + 1) / 3, 9, r"\fscx60\fscy60\t(0,120,\fscx100\fscy100)\alpha&H20&", 10)
    T_(540, 1838, 44, "&HFFFFFF&", "どこが、おかしい？", w1, w1 + QZ, 6, "", 5)
    T_(540, 78, 46, "&H30E0FF&", "答え：商品がひとつ、", k0, k1, 6, pop, 5)
    T_(540, 150, 46, "&H30E0FF&", "宙にういていた", k0 + 0.05, k1, 6, pop, 5)
    T_(540, 1838, 44, "&HFFFFFF&", "「異常あり」で、レイに報告", k0 + 0.02, k1, 6, r"\fad(60,60)", 5)
    T_(540, 78, 52, "&HFFFFFF&", "最後に、あなたを", r0, r1, 6, pop, 5)
    T_(540, 150, 58, "&H30E0FF&", "店のキャラでたとえます", r0 + 0.05, r1, 6, pop, 5)
# 最後：遊び方の入口
box(0, 0, 1080, 1920, "&H000000&", "&H18&", G1, END, 7, r"\fad(150,0)")
T_(540, 640, 96, "&H30E0FF&", "深夜2時の夜勤", G1, END, 8, pop, 8)
T_(540, 780, 50, "&HFFFFFF&", "インストール不要", G1 + 0.1, END, 8, pop, 5)
T_(540, 850, 44, "&HFFFFFF&", "スマホのブラウザで、そのまま遊べます", G1 + 0.15, END, 8, pop, 5)
T_(540, 960, 40, "&HFFFFFF&", "5晩モード ／ 無限モード（ランキング）", G1 + 0.25, END, 8, pop, 4)
T_(540, 1120, 56, "&H30E0FF&", CTA, G1 + 0.35, END, 8, pop, 6)
T_(540, 1200, 38, "&HFFFFFF&", "henna-sekai.github.io/2am-konbini", G1 + 0.35, END, 8, pop, 4)
open(os.path.join(HERE, ASSN), "w", encoding="utf-8").write("\n".join(ass) + "\n")

# ---- 映像：録画を区間ごとに切って速さを変え、0.82倍でまん中に（上下に文字の帯）。最後は最後のコマを止めて暗く
W, H, Y0 = 886, 1574, 196
if QUIZ:   # 歩き終わりのコマで QZ 秒止める
    fc = "[0:v]split=2[q0][q1];[q0]trim=end=%.4f,setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration=%.3f[qa];[q1]trim=start=%.4f,setpts=PTS-STARTPTS[qb];[qa][qb]concat=n=2:v=1:a=0[q];" % (WE, QZ, WE)
    fc += "[q]scale=%d:%d:flags=lanczos,setsar=1[g];" % (W, H)
else:
    fc = "[0:v]scale=%d:%d:flags=lanczos,setsar=1[g];" % (W, H)
fc += "[g]tpad=stop_mode=clone:stop_duration=%.2f[g2];" % END_HOLD
fc += "color=c=0x14161c:s=1080x1920:r=30:d=%.2f[bg];[bg][g2]overlay=%d:%d:shortest=1[v0];" % (END, (1080 - W) // 2, Y0)
fc += ("[v0]drawbox=x=%d:y=%d:w=%d:h=%d:color=0x2fa05a:t=6[v1];[v1]ass=" % ((1080 - W) // 2 - 6, Y0 - 6, W + 12, H + 12)) + ASSN + "[v]"
# ---- 音：ゲームの音だけ（bgm を小さく・レイの声・タップ・正解・チャイム）
A = [("bgm", 0.0, 0.22), ("v_intro", 0.15, 1.0)] + ([("tap", WE + k * QZ / 3, 0.6) for k in range(3)] if QUIZ else []) + [("tap", T[2][0] + 0.05, 0.9), ("ok", T[2][0] + 0.2, 0.7),
     ("v_good", T[2][0] + 0.45, 1.0), ("reveal", T[3][0], 0.6), ("chime", G1 + 0.02, 0.8)]
ins = ["-i", SRC]
af = []
for k, (n, at, g) in enumerate(A):
    ins += ["-i", os.path.join(SND, n + ".mp3")]
    af.append("[%d:a]aresample=48000,volume=%.2f,adelay=%d|%d[a%d]" % (k + 1, g, int(at * 1000), int(at * 1000), k))
af.append("".join("[a%d]" % k for k in range(len(A))) + "amix=inputs=%d:normalize=0:duration=longest,atrim=0:%.3f,afade=t=out:st=%.2f:d=0.4,loudnorm=I=-14:TP=-1.5:LRA=11[a]" % (len(A), END, END - 0.4))
cmd = ["ffmpeg", "-v", "error", "-y"] + ins + ["-filter_complex", fc + ";" + ";".join(af), "-map", "[v]", "-map", "[a]",
       "-c:v", "libx264", "-preset", "medium", "-crf", "18", "-pix_fmt", "yuv420p", "-r", "30", "-c:a", "aac", "-b:a", "192k", "-ar", "48000", "-t", "%.3f" % END, OUT]
subprocess.run(cmd, cwd=HERE, check=True)
print("wrote", OUT, "dur %.2f" % END, "segments", [(round(a, 2), round(b, 2), c) for a, b, c in T])
