"""
make_reel_kb30.py ― 『深夜2時のコンビニ ―異形接客マニュアル―』第30話「ご一緒に、いかがですか」（吸血鬼）
  1) --voice で声（kb30_voice.npy / kb30_lines.json）。台詞の途中に0.5秒以上の無音があれば知らせる
  2) create_kb30.py → post_kb6.py --src frames_KB30 --dst frames_KB30_post で絵
  3) 引数なしで 絵＋声＋効果音＋BGM＋UI＋字幕 → kb_ep30.mp4（--ui なら音と字幕だけ）
  型A バトル一本。L0。§19 C3（1つ、おかしな所があります：防犯ミラーにレイが映っていない）＋F1・F2。
  冒頭で第29話の予告（吸血鬼）を回収。絶対事項：バトル・レシート（3.5秒以上）・予告の「当てた人は、次の話で紹介します」。
  試し（第29〜31話）：最後の約2秒に「続きは明日、深夜2時。／フォローして待ってて」。
  当てた人：環境変数 KB30_WINNERS（ユーザーに聞いた名前。いなければ「なし」）。未設定のまま本番は作らない。
"""
import os, sys, json, subprocess, wave, math
import numpy as np
import make_reel as R
import s_sfx as X
import s_bgm as B
import s_hit as K
import make_reel_kb11 as K11
from kb_lines import KB30 as LINES0
from kb30_timing import *
import kb30_timing as TM
import kb_brand

HERE = os.path.dirname(os.path.abspath(__file__))
FPS, SR = 24, R.SR
TAIL = 0.0
# 第29話の予告（吸血鬼）を当てた人（ユーザーに聞いて入れる。作らない）
WINNERS = os.environ.get("KB30_WINNERS")
NONE_WIN = WINNERS in ("なし", "")
if WINNERS is None and "--voice" not in sys.argv and "--ui" not in sys.argv:
    sys.exit("KB30_WINNERS が未設定：第29話の予告を当てた人をユーザーに聞いて入れる（いなければ「なし」）")
# 絵を止める所（描いた絵の時刻, 秒数）：当てた人がいれば、レイの「いらっしゃいませ」の前で 1.6秒止めて、レイの声で一言返す
HOLDS = [(2.1, 1.6)] if (WINNERS and not NONE_WIN) else []
def sh(t): return t + sum(h for a, h in HOLDS if t >= a)
for _k in [k for k in dir(TM) if k.isupper()]:
    globals()[_k] = sh(getattr(TM, _k))
DUR = END
R.DUR = DUR; R.MIX = np.zeros((R.n_(DUR) + SR, 2)); add = R.add
HOLD = bool(HOLDS); HOLD_AT = HOLDS[0][0] if HOLD else 0.0
HOLD_LINES = [(HOLD_AT + 0.3, HOLD_AT + 1.45, "…よく、\\N見てますね", "よく、みてますね", "normal", "rei")] if HOLD else []
VAMP_VOICE = int(os.environ.get("VAMP_VOICE", "1143949696"))       # 宗周定昌：低く、気どった話し方
R.VV_CAST.update({
    "rei": (888753763, 888753763, -0.03, 1.05, 0.7),        # レイ：低めで淡々
    "shin": (2051283137, 2051283137, 0.0, 1.3, 1.4),        # 新人くん：あわてる
    "vamp": (VAMP_VOICE, VAMP_VOICE, -0.04, 0.9, 1.15),      # 吸血鬼：低く、気どって
    "bat": (VAMP_VOICE, VAMP_VOICE, 0.12, 1.1, 1.3),         # 小さなこうもり：同じ声を高く（同じ人だとわかる）
})
R.VOICE.update({"rei": (0, 0, 1.1, 0.03), "shin": (0, 0, 1.1, 0.03), "vamp": (0, 0, 1.1, 0.05), "bat": (0, 0, 1.1, 0.03)})
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
R.LINES = sorted([(sh(a), sh(b)) + tuple(r) for a, b, *r in LINES0] + HOLD_LINES, key=lambda l: l[0])
R.RETAKE_MIN, R.RETAKES = 0.66, 24
R.VV_READ[:0] = [("映って", "うつって"), ("鏡", "かがみ"), ("抜き", "ぬき"), ("中です", "ちゅうです"), ("一緒", "いっしょ"), ("最強", "さいきょう"), ("平気", "へいき"), ("♪", "")]
R.VV_READ += [("深夜", "しんや"), ("へいき", "ヘイキ"), ("レイさん、", "レイさん")]   # 「へ」を助詞（え）と読む・読点の間0.54秒
VOICE_NPY = os.path.join(HERE, "kb30_voice.npy"); LINES_JSON = os.path.join(HERE, "kb30_lines.json")
if HOLD:   # 止めを入れた版の声は別ファイル（描画用の kb30_lines.json を変えない）
    VOICE_NPY = os.path.join(HERE, "kb30_reel_voice.npy"); LINES_JSON = os.path.join(HERE, "kb30_reel_lines.json")

STY = (
    "Style: shape,{f},20,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,0,0,0,0,100,100,0,0,1,0,0,7,0,0,0,1\n"
    "Style: rei,{f},70,&H00FFFFFF,&H00FFFFFF,&H00205020,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: shin,{f},70,&H00A0F0FF,&H00A0F0FF,&H00103050,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: vamp,{f},70,&H00C8C8FF,&H00C8C8FF,&H00200070,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: bat,{f},70,&H00C8C8FF,&H00C8C8FF,&H00200070,&H00000000,-1,0,0,0,100,100,1,0,1,8,0,5,16,16,0,1\n"
    "Style: count,{f},84,&H00FFFFFF,&H00FFFFFF,&H00000000,&H00000000,-1,0,0,0,100,100,2,0,1,8,0,5,0,0,0,1\n")

# ---- 接客バトル：吸血鬼 × レイ（絶対事項：毎話バトル）
FIGHT = NANDA + 1.0; HUD0 = FIGHT - 0.6; HUD_END = KAERU - 0.1
D1 = KOMORI + 0.7; D2 = KAMI + 0.5                       # こうもり分身・かみつきの瞬間（create_kb30 と同じ）
def ramp(t, t0, d): return min(1.0, max(0.0, (t - t0) / d))
def hp_vamp(t):
    return 100 - 33 * ramp(t, HIT1, 0.3) - 33 * ramp(t, HIT2, 0.3) - 34 * ramp(t, HIT3, 0.3)
def hp_rei(t):
    return 100 - 30 * ramp(t, D1, 0.3) - 35 * ramp(t, D2, 0.3)

# ---- レシート（絶対事項）：K.O. のあと、決め台詞の前。表示 3.5秒以上・全行そろって 2.5秒以上
RECEIPT_ROWS = [("深夜2時のコンビニ", 36, "&H202020&"), ("3:10　担当 レイ", 22, "&H404040&"),
                ("にんにく増量 ×1　　　 ¥0", 26, "&H202020&"), ("ガーリックトースト（試食）¥0", 26, "&H202020&"),
                ("――――――――――――", 22, "&H606060&"),
                ("合計　¥0", 42, "&H202020&"), ("お支払い　なし", 28, "&H202020&"),
                ("鏡：異常なし", 28, "&H2020C0&")]
RECEIPT_SHOW = (5.05, 3.86)
_last = RECEIPT + 0.35 + 0.12 * (len(RECEIPT_ROWS) - 1)
assert abs(RECEIPT_SHOW[0] - ((TAG - 0.15) - RECEIPT)) < 0.02 and abs(RECEIPT_SHOW[1] - ((TAG - 0.15) - _last)) < 0.02, "RECEIPT_SHOW を実際の時刻に合わせる"
assert RECEIPT_SHOW[0] >= 3.5 and RECEIPT_SHOW[1] >= 2.5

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
    def NOTE(x, y, txt, t0, t1, fs=40):
        w = int(fs * 0.95 * len(txt)) + 40
        S(t0, t1, rect(x - w // 2, y - fs // 2 - 14, x + w // 2, y + fs // 2 + 14), "&H20E0FF&", "&H00&", 15, pop + r"\fad(60,120)")
        T(x, y, fs, "&H101010&", txt, t0, t1, 16, pop + r"\fad(60,120)", 0)
    def move(t0, t1, small, name, col):
        S(t0, t1, para(0, 300, 620, 410, 30), "&H000000&", "&H40&", 12, r"\move(-620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an4\move(-300,325,30,325,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % small, 13)
        E(t0, t1, "count", r"{\an4\move(-300,375,30,375,0,120)\fs%d\c%s\3c&H000000&\bord6\i1\fad(0,150)}%s" % (min(50, int(640 / max(1, len(name)))), col, name), 13)
    def emove(t0, t1, small, name, y0=840):
        S(t0, t1, para(100, y0, 720, y0 + 110, 30), "&H302010&", "&H30&", 12, r"\move(620,0,0,0,0,120)\fad(0,150)")
        E(t0, t1, "count", r"{\an6\move(1020,%d,690,%d,0,120)\fs30\c&HFFFFFF&\3c&H000000&\bord3\i1\fad(0,150)}%s" % (y0 + 25, y0 + 25, small), 13)
        E(t0, t1, "count", r"{\an6\move(1020,%d,690,%d,0,120)\fs%d\c&HFFF0E8&\3c&H000000&\bord6\i1\fad(0,150)}%s" % (y0 + 75, y0 + 75, min(50, int(560 / max(1, len(name)))), name), 13)
    def flash(t0, col="&HFFFFFF&"):
        S(t0, t0 + 0.25, rect(0, 0, 720, 1280), col, "&H60&", 19, r"\fad(0,220)")
    def dmg(x, y, txt, t0, col="&H3030FF&"):
        T(x, y, 54, col, txt, t0, t0 + 0.8, 18, r"\move(%d,%d,%d,%d,0,800)\t(500,800,\alpha&HFF&)" % (x, y, x, y - 60), 5)
    def bar(x0, x1, y0, y1, hpf, t0, t1, col):
        t = t0; step = 1 / 24
        while t < t1 - 1e-6:
            u = min(t1, t + step); hk = max(0.0, hpf(t)); low = hk <= 40
            S(t, u, para(x0 - 4, y0 - 4, x1 + 4, y1 + 4), "&H101010&", "&H20&", 11)
            if hk > 0: S(t, u, para(x0, y0, x0 + (x1 - x0) * hk / 100, y1), ("&H3030F0&" if int(t * 6) % 2 else "&H2020C0&") if low else col, "&H00&", 12)
            t = u
    # ---- 冒頭：見出し → 前回の答え（第29話の予告の回収）
    A0 = 1.95
    S(0.0, A0, rect(0, 60, 720, 250), "&H000000&", "&H30&", 10)
    T(360, 118, 52, "&HFFFFFF&", "深夜2時、", 0.0, A0, 11, "", 5)
    T(360, 200, 56, "&HC8C8FF&", "映らない客", 0.0, A0, 11, "", 6, "&H200070&")
    A1 = FAIR - 0.1
    S(A0, A1, rect(30, 60, 690, 340), "&H000000&", "&H28&", 14, pop)
    T(360, 108, 34, "&H30E0FF&", "前回の「次の客は、だれ？」の答え", A0, A1, 15, pop, 3)
    T(360, 175, 64, "&HC8C8FF&", "吸血鬼", A0 + 0.3, A1, 15, pop, 6, "&H200070&")
    if NONE_WIN:   # 当てた人がいない（ユーザー確認）
        T(360, 250, 34, "&HFFFFFF&", "当てた人：なし", A0 + 0.7, A1, 15, pop, 4)
        T(360, 300, 24, "&HC0C0C0&", "次の公開までに当てた人は、動画で紹介します", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    else:
        names = [w for w in WINNERS.split("／") if w]
        if len(names) == 1:
            T(360, 250, 32 if len(WINNERS) > 16 else 38, "&HFFFFFF&", "当てた人：" + WINNERS, A0 + 0.7, A1, 15, pop, 4)
            T(360, 300, 28, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
        else:   # 何人もいるとき：2行に分ける（第30話：3人）
            T(360, 238, 30, "&HFFFFFF&", "当てた人：" + names[0], A0 + 0.7, A1, 15, pop, 4)
            T(360, 280, 30, "&HFFFFFF&", "・".join(names[1:]), A0 + 0.7, A1, 15, pop, 4)
            T(360, 318, 24, "&HC0C0C0&", "おめでとうございます", A0 + 1.0, A1, 15, r"\fad(150,0)", 2)
    NOTE(360, 1200, "※吸血鬼＝血を吸う夜の怪物。鏡に映らない", NUKI + 0.3, FAIR + 1.0, 28)
    # ---- 接客バトル（HUD）
    bar(210, 700, 70, 102, hp_vamp, HUD0, HUD_END, "&HC8C8FF&")
    T(130, 86, 24, "&HC8C8FF&", "吸血鬼", HUD0, HUD_END, 13, "", 3)
    T(585, 125, 22, "&HFFFFFF&", "鏡に映らない客", HUD0, HUD_END, 13, "", 2)
    bar(210, 560, 150, 172, hp_rei, HUD0, HUD_END, "&HF0C040&")
    T(112, 161, 24, "&HFFFFFF&", "レイ", HUD0, HUD_END, 13, "", 3)
    T(360, 560, 64, "&HFFFFFF&", "ROUND 1", FIGHT - 0.6, FIGHT, 17, pop + r"\i1", 6)
    T(360, 570, 150, "&H30C0FF&", "FIGHT!", FIGHT, FIGHT + 0.8, 17, r"\i1\frz6\fscx220\fscy220\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 9, "&H000060&")
    emove(KOMORI + 0.1, DARAKE - 0.1, "吸血鬼の技", "こうもり分身")
    flash(D1, "&HE0E0E0&"); dmg(470, 200, "-30", D1)
    emove(KAMI + 0.1, GOISSHO - 0.1, "吸血鬼の技", "かみつき")
    flash(D2, "&H4040C0&"); dmg(470, 200, "-35", D2)
    T(360, 660, 90, "&H3030FF&", "PINCH", D2 + 0.2, GOISSHO - 0.05, 17, pop + r"\i1\frz-5", 7, "&HFFFFFF&")
    # ---- 反撃：ご一緒に、いかがですか（接客技⑮）。品は画面のカード（小物には書かない）
    T(360, 700, 96, "&H30E0FF&", "COUNTER", GOISSHO + 0.1, GOISSHO + 0.9, 18, r"\i1\frz-6\fscx200\fscy200\t(0,90,\fscx100\fscy100)\t(600,800,\alpha&HFF&)", 8, "&H003060&")
    move(GOISSHO + 0.1, KO - 0.05, "接客技⑮", "ご一緒にいかがですか", "&HFFC060&")
    C0, C1 = HIT1 - 0.35, KO + 0.3
    S(C0, C1, rect(110, 860, 610, 1150), "&HF4F6F6&", "&H00&", 14, pop)
    S(C0, C1, rect(110, 860, 610, 920), "&H405060&", "&H00&", 15, pop)
    T(360, 890, 32, "&HFFFFFF&", "ご一緒に、いかがですか", C0, C1, 16, pop, 0)
    rows = [("1　にんにく増量", "&H202020&", HIT1), ("2　ガーリックトースト", "&H202020&", HIT2), ("3　試食どうぞ", "&H2020C0&", HIT3)]
    for k, (txt, col, h) in enumerate(rows):
        T(360, 965 + 62 * k, 40, col, txt, h, C1, 16, pop, 0)
        flash(h); dmg(430, 130, "-33" if k < 2 else "-34", h, "&H30E0FF&")
        T(600, 260, 44, "&H30E0FF&", "%d HIT" % (k + 1), h, (rows[k + 1][2] if k < 2 else KO + 1.0), 17, pop + r"\i1", 5)
    T(360, 560, 190, "&H2020F0&", "K.O.", KO, KO + 1.0, 18, r"\fscx135\fscy135\t(0,140,\fscx100\fscy100)\i1\frz8\fad(0,200)", 10, "&HFFFFFF&")
    # ---- レシート（絶対事項）
    R0, R1 = RECEIPT, TAG - 0.15
    S(R0, R1, rect(150, 70, 570, 640), "&HF8FAFA&", "&H00&", 13, r"\move(0,-560,0,0,0,400)\fad(0,200)")
    y = 120
    for k, (txt, fs, col) in enumerate(RECEIPT_ROWS):
        t0 = R0 + 0.35 + 0.12 * k
        E(t0, R1, "count", r"{\an5\pos(360,%d)\fs%d\c%s\bord0\fad(80,200)}%s" % (y, fs, col, txt), 14)
        y += {36: 50, 22: 42, 26: 52, 42: 66, 28: 56}[fs]
    # ---- §19 C3：決め台詞のあと「1つ、おかしな所があります」（答え：防犯ミラーに、レイが映っていない）
    S(TAG + 1.0, NEXT - 0.05, rect(60, 965, 660, 1060), "&H000000&", "&H30&", 14, pop)
    T(360, 1012, 50, "&H30E0FF&", "1つ、おかしな所があります", TAG + 1.0, NEXT - 0.05, 15, pop, 4)
    # ---- §19 F1＋F2：次の客の影（決め台詞のあと）。予告カードは下（通路の奥の影にかけない）
    S(NEXT, END, rect(40, 880, 680, 1195), "&H000000&", "&H30&", 14, pop)
    T(360, 935, 44, "&HE0E0FF&", "次の夜――", NEXT, END, 15, pop, 4)
    T(360, 1010, 44, "&HFFFFFF&", "だれもいないのに、おかしが減る", NEXT + 0.2, END, 15, pop, 5)
    T(360, 1085, 36, "&H30E0FF&", "ヒント：おかっぱ", NEXT + 0.6, END, 15, r"\fad(150,0)", 3)
    T(360, 1150, 32, "&HFFFFFF&", "当てた人は、次の話で紹介します", NEXT + 0.9, END, 15, r"\fad(150,0)", 3)   # 絶対事項（毎話）
    # ---- フォローのテロップ（2026-12-12 ユーザー指示・第29〜31話の3話だけ試す）：予告と同時に、最後の約2秒、大きく。
    #      天井（上）・通路の奥の影（中ほど）・予告カード（下）にかけない帯（y 225〜465）に置く
    F0 = END - 2.2
    S(F0, END, rect(30, 225, 690, 465), "&H000000&", "&H20&", 14, pop)
    T(360, 295, 58, "&HFFFFFF&", "続きは明日、深夜2時。", F0, END, 15, pop, 5)
    T(360, 395, 58, "&H30E0FF&", "フォローして待ってて", F0 + 0.15, END, 15, pop, 5)
    # ---- 字幕
    starts = sorted(l[0] for l in R.LINES)
    for st_, en, text, _, _, who in R.LINES:
        nxt = min([s2 for s2 in starts if s2 > st_] + [END])
        y_ = 1130 if st_ >= TAG - 0.01 else 1060   # 決め台詞：C3 の文字（その上）と重ねない
        if HIT1 - 0.4 <= st_ < KO + 0.3: y_ = 760                        # ご一緒にのカード（下）と重ねない
        if HOLD and who == "rei" and HOLD_AT <= st_ < HOLD_AT + 1.6: text = "（レイ）" + text   # シンが映っている中のレイの声（字幕だけに名前）
        E(st_, min(en, nxt), who, r"{\an5\pos(360,%d)\fad(40,100)}%s" % (y_, text), 9)
    T(360, 1250, 24, "&HC0C0C0&", "深夜2時のコンビニ ―異形接客マニュアル―", TAG + 0.6, END, 16, r"\fad(200,0)", 2)
    head = R.ASS_HEAD.replace("{f}", R.FONT).replace("\n[Events]", STY.replace("{f}", R.FONT) + "\n[Events]")
    open(path, "w", encoding="utf-8").write(head + "\n".join(ev) + "\n")

# ---------------------------------------------------------------- 効果音・BGM
tone, sweep, bigthud = K11.tone, K11.sweep, K11.bigthud
def mx(*a):
    out = np.zeros(max(len(x) for x in a))
    for x in a: out[:len(x)] += x
    return out
def printer(sec=0.8):
    tt = R.tt(sec); return R.bp(R.noise(sec), 1500, 6000) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * 28 * tt))) * 0.4 * np.minimum(1, (sec - tt) / 0.05)
def flap(sec=0.35):
    """マントが、ばさっ"""
    return R.bp(R.noise(sec), 200, 2500) * R.dec(sec, 0.1) * 0.7
def flutter(sec=1.0, rate=14):
    """こうもりの、ぱたぱた"""
    tt = R.tt(sec); return R.bp(R.noise(sec), 900, 4500) * (0.5 + 0.5 * np.sign(np.sin(2 * np.pi * rate * tt))) * 0.35 * np.minimum(1, np.minimum(tt / 0.1, (sec - tt) / 0.2))
def bite():
    """がぶっ"""
    return mx(R.lp(R.kick(160, 60, 0.15, 0.04), 900) * 0.7, R.bp(R.noise(0.08), 1500, 5000) * R.dec(0.08, 0.02) * 0.4)
def poof():
    """ぼふん（こうもりになる）"""
    return mx(R.lp(R.noise(0.5), 1200) * R.dec(0.5, 0.15) * 0.6, tone(600, 0.3, 0.1) * 0.15)
def crinkle(sec=0.6):
    """おかしの袋の、かさかさ"""
    tt = R.tt(sec); return R.bp(R.noise(sec), 2500, 9000) * (np.random.RandomState(3).rand(len(tt)) > 0.85) * 0.5
def bgm():
    t = 0.0                                                            # 冒頭：あやしい（低い和音）
    while t < FIGHT - 0.2:
        add(B.pad([B.nf(n) for n in ("D2", "A2", "F3")], 2.2, 600), t, 0.06); t += 2.0
    beat = 60 / 132; t = FIGHT; k = 0                                  # バトル：ワルツ風の、あやしい足どり
    while t < GOISSHO - 0.1:
        if k % 3 == 0: add(R.lp(R.kick(90, 45, 0.22, 0.07), 800), t, 0.14)
        add(B.chip(B.nf(["D4", "F4", "A4", "G#4", "A4", "F4"][k % 6]), 0.16, 0.4), t, 0.04)
        t += beat; k += 1
    beat = 60 / 150; t = GOISSHO + 0.3; k = 0                          # 反撃：てきぱき
    while t < KO - 0.2:
        add(B.chip(B.nf(["A4", "C5", "E5", "C5"][k % 4]), 0.09, 0.3), t, 0.035)
        if k % 2 == 0: add(R.lp(R.kick(110, 55, 0.2, 0.06), 1000), t, 0.12)
        t += beat; k += 1
    t = KO + 0.3                                                       # ほっこり：オルゴール
    mel = ["C5", "E5", "G5", "E5", "F5", "A5", "G5", "E5", "D5", "F5", "E5", "C5"]
    k = 0
    while t < TAG - 0.8:
        add(B.music_box(B.nf(mel[k % len(mel)]), 1.4), t, 0.045)
        if k % 4 == 0: add(B.pad([B.nf(n) for n in ("C3", "G3", "E4")], 2.6, 800), t, 0.03)
        t += 0.5; k += 1
    B.lofi_drums(add, RECEIPT, HEIKI - 0.2, 84, 0.5)

def build_sfx():
    bgm()
    add(flap(), 0.1, 0.5); add(tone(220, 0.6, 0.4), IRI, 0.12)
    add(flap(), NANDA + 0.2, 0.5)
    add(K.hit(1.2), FIGHT, 0.45); add(K.whoosh(0.3), FIGHT - 0.1, 0.3)
    add(flap(0.5), KOMORI + 0.05, 0.6); add(flutter(KAMI - KOMORI - 0.3), KOMORI + 0.1, 0.5)
    for k in range(4): add(flutter(0.3, 18), DARAKE + 0.2 + 0.35 * k, 0.4, 0.6 * (-1) ** k)   # 横切る
    add(K.hit(1.2), D1, 0.45)
    add(K.whoosh(0.3), KAMI + 0.1, 0.35); add(bite(), D2, 0.7); add(K.hit(1.2), D2, 0.35)
    for k, h in enumerate((HIT1, HIT2, HIT3)):
        add(K.whoosh(0.2, 300, 3000), h - 0.2, 0.2); add(K.hit(1.1), h, 0.4)
    add(bigthud(), KO, 0.4); add(K11.ko_bell(), KO, 0.3); add(poof(), KO + 0.1, 0.6)
    add(flutter(0.8, 10), KAERU - 0.4, 0.3); add(flutter(1.6, 10), SAIKYO + 0.2, 0.3)
    add(printer(0.8), RECEIPT + 0.3, 0.5); add(printer(0.6), RECEIPT + 1.2, 0.4)

def gap_check(voice, lines):
    """台詞の途中に 0.5秒以上の無音（途切れ。読点の間は0.4秒台まで出るので0.5秒から）があれば、その台詞を返す（第26話の「急いでんだよ」の反省）"""
    bad = []
    env = np.abs(voice).max(axis=1) if voice.ndim == 2 else np.abs(voice)
    w = int(SR * 0.02)
    for st_, en, text, _, _, who in lines:
        seg = env[R.n_(st_):R.n_(en)]
        if len(seg) < w * 4: continue
        fr = np.array([seg[i:i + w].max() for i in range(0, len(seg) - w, w)])
        on = np.where(fr > 0.02)[0]
        if len(on) < 2: bad.append((st_, text, "無音")); continue
        inner = fr[on[0]:on[-1] + 1] <= 0.02
        run = mxrun = 0
        for v in inner:
            run = run + 1 if v else 0; mxrun = max(mxrun, run)
        if mxrun * 0.02 >= 0.5: bad.append((st_, text, "途中の無音 %.2f秒" % (mxrun * 0.02)))
    return bad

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
    add(tone(880, 0.8, 0.15), NEXT + 0.1, 0.15)
    add(crinkle(0.7), NEXT + 0.7, 0.35, -0.3)                                               # かさかさ（おかしの袋）
    for k in range(3): add(R.lp(R.noise(0.05), 1500) * R.dec(0.05, 0.015) * 0.4, NEXT + 1.6 + 0.18 * k, 0.25, -0.3)   # とことこ
    add(tone(110, 2.0, 1.5) * 0.5, NEXT + 0.3, 0.3)                                         # ひくい、ぶうん
    R.MIX = voice + X.duck(R.MIX, voice)
    out = R.MIX[: R.n_(DUR + TAIL)].copy()
    out[-R.n_(0.6):] *= np.linspace(1, 0, R.n_(0.6))[:, None] ** 1.5           # 最後は0.6秒かけて小さくする
    out = np.tanh(out * 1.1 / max(1e-9, np.percentile(np.abs(out), 99.9))) * 0.8
    wav = os.path.join(HERE, "kb30_audio.wav")
    with wave.open(wav, "wb") as w:
        w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((out * 32767).astype("<i2").tobytes())
    ass = os.path.join(HERE, "kb30_ui.ass"); build_ui(ass)
    if "--ui" in sys.argv: print("wrote", wav, ass); return
    mp4 = os.path.join(HERE, "kb_ep30.mp4")
    src = os.path.join(HERE, "frames_KB30_post" if os.path.isdir(os.path.join(HERE, "frames_KB30_post")) else "frames_KB30", "%04d.png")
    if HOLD:
        cuts = [0.0] + [a for a, _ in HOLDS]; n = len(cuts)
        hold = "[0:v]split=%d%s;" % (n, "".join("[h%d]" % i for i in range(n)))
        for i in range(n):
            tr = "trim=start=%.4f" % cuts[i] + (":end=%.4f" % cuts[i + 1] if i + 1 < n else "")
            pad = ",tpad=stop_mode=clone:stop_duration=%.3f" % HOLDS[i][1] if i + 1 < n else ""
            hold += "[h%d]%s,setpts=PTS-STARTPTS%s[g%d];" % (i, tr, pad, i)
        hold += "".join("[g%d]" % i for i in range(n)) + "concat=n=%d:v=1:a=0[s];[s]" % n
    else: hold = "[0:v]"
    fc = hold + "tpad=stop_mode=clone:stop_duration=0.5[b];[b]ass=kb30_ui.ass[v]"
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
        bad = gap_check(R.MIX, R.LINES)
        for b in bad: print("GAP", *b)
        np.save(VOICE_NPY, R.MIX)
        json.dump([list(l) for l in R.LINES], open(LINES_JSON, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
        print("wrote", VOICE_NPY, LINES_JSON, "GAP なし" if not bad else "GAP あり：作り直す"); return
    render_mp4()

if __name__ == "__main__":
    main()
