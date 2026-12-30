"""
kb_finalize_patch.py ― make_reel_kbNN.py に「保管版（hold）／確定版（final）」の切りかえを入れる（第38話から）
  python3 kb_finalize_patch.py NN
入る物：
  KBNN_OUT        版の名前（hold／final_instagram／final_youtube／final_tiktok）。kb_epNN_<OUT>.mp4・音・字幕も別名。
                  空のまま、すでに kb_epNN.mp4 があるときは止まる（保管版を上書きしない）。
  KBNN_WINNERS=未確認  当てた人が未確認の仮版：「当てた人：確認中」と、画面全体に「仮版・公開不可」の透かし。
  KBNN_WIN_SCOPE  確認できた媒体（例「Instagram・YouTube」）。未確認の媒体があるときに、名前の出どころとして小さく出す。
"""
import sys, re
n = int(sys.argv[1]); p = "make_reel_kb%d.py" % n
s = open(p, encoding="utf-8").read()
if "KB%d_OUT" % n in s: sys.exit("もう入っている：" + p)
def R(a, b):
    global s
    assert a in s, a
    s = s.replace(a, b, 1)
K = "KB%d" % n; k = "kb%d" % n
R('NONE_WIN = WINNERS in ("なし", "")\n',
  'NONE_WIN = WINNERS in ("なし", "")\n'
  'PENDING = WINNERS == "未確認"                   # 当てた人が未確認の仮版（公開不可）：「当てた人：確認中」＋透かし\n'
  'SCOPE = os.environ.get("%s_WIN_SCOPE", "")      # 確認できた媒体（全部確認ずみなら空）\n'
  'NEUTRAL = os.environ.get("%s_NEUTRAL", "0") == "1"   # 正解者なしでも「当てた人：なし」を出さない中立表示\n'
  'OUT = os.environ.get("%s_OUT", "")              # 版の名前（hold／final_instagram …）。別名で書く\n'
  'SUF = ("_" + OUT) if OUT else ""\n'
  'if not OUT and os.path.exists(os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb_ep%d.mp4")) and "--voice" not in sys.argv and "--ui" not in sys.argv:\n'
  '    sys.exit("kb_ep%d.mp4（保管版）がすでにある：上書きしない。%s_OUT=hold か final_<媒体> をつける")\n' % (K, K, K, n, n, K))
R('WIN_HOLDS = [(1.90, 1.6)] if (WINNERS and not NONE_WIN) else []', 'WIN_HOLDS = [(1.90, 1.6)] if (WINNERS and not NONE_WIN and not PENDING) else []')
R('VOICE_NPY = os.path.join(HERE, "%s_reel_voice.npy"); LINES_JSON = os.path.join(HERE, "%s_reel_lines.json")' % (k, k),
  'VOICE_NPY = os.path.join(HERE, "%s_reel_voice%%s.npy" %% SUF); LINES_JSON = os.path.join(HERE, "%s_reel_lines%%s.json" %% SUF)' % (k, k))
R('    if NONE_WIN:   # 当てた人がいない（ユーザー確認）\n        T(360, 250, 34, "&HFFFFFF&", "当てた人：なし", A0 + 0.5, A1, 15, pop, 4)',
  '    if PENDING:   # 未確認：なしと書かない（仮版・公開不可）\n'
  '        T(360, 250, 34, "&HFFFFFF&", "当てた人：確認中", A0 + 0.5, A1, 15, pop, 4)\n'
  '        T(360, 300, 24, "&HC0C0C0&", "（仮版・公開不可：確認後に差し替え）", A0 + 0.7, A1, 15, r"\\fad(150,0)", 2)\n'
  '    elif NONE_WIN and (SCOPE or NEUTRAL):   # 確認できた媒体には正解者なし・未確認の媒体あり → 「なし」と言い切らない中立の表示\n'
  '        pass   # カードは「前回の『次の客は、だれ？』の答え／（答え）」だけ\n'
  '    elif NONE_WIN:   # 全媒体を確認して当てた人がいない\n'
  '        T(360, 250, 34, "&HFFFFFF&", "当てた人：なし", A0 + 0.5, A1, 15, pop, 4)')
s = s.replace('"おめでとうございます", A0 + 1.0', '"おめでとうございます" + ("（%s）" % SCOPE if SCOPE else ""), A0 + 1.0')
s = s.replace('T(360, 300, 28, "&HC0C0C0&", "おめでとうございます"', 'T(360, 300, 28 if not SCOPE else 22, "&HC0C0C0&", "おめでとうございます"')
s = s.replace('T(360, 318, 24, "&HC0C0C0&", "おめでとうございます"', 'T(360, 318, 24 if not SCOPE else 20, "&HC0C0C0&", "おめでとうございます"')
R('    head = R.ASS_HEAD.replace(',
  '    if PENDING:   # 仮版の透かし（最初から最後まで）\n'
  '        T(360, 640, 64, "&H3030FF&", "仮版・公開不可", 0.0, END + 1, 30, r"\\frz25\\alpha&H70&", 4, "&HFFFFFF&")\n'
  '    head = R.ASS_HEAD.replace(')
R('path = os.path.join(HERE, "%s_name.png")' % k, 'path = os.path.join(HERE, "%s_name%%s.png" %% SUF)' % k)
R('wav = os.path.join(HERE, "%s_audio.wav")' % k, 'wav = os.path.join(HERE, "%s_audio%%s.wav" %% SUF)' % k)
R('ass = os.path.join(HERE, "%s_ui.ass"); build_ui(ass)' % k, 'ass = os.path.join(HERE, "%s_ui%%s.ass" %% SUF); build_ui(ass)' % k)
R('mp4 = os.path.join(HERE, "kb_ep%d.mp4")' % n, 'mp4 = os.path.join(HERE, "kb_ep%d%%s.mp4" %% SUF)' % n)
R('[b]ass=%s_ui.ass"' % k, '[b]ass=%s_ui%%s.ass" %% SUF' % k)
open(p, "w", encoding="utf-8").write(s)
print("patched", p)
