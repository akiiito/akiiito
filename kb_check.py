"""深夜2時のコンビニ：台本・タイミングの自動チェック（制作前の品質管理）。
使い方:  python3 kb_check.py 12      … 第12話だけ
         python3 kb_check.py all     … 全話＋実績（kb_metrics.csv）と並べる
見るところ（kb_production_rules.md の「数値ルール」と対応）:
  最初の声/文字が出る時刻、3〜10秒の空白、5秒を超える空白、字幕1行の長さ、
  決め台詞の有無・直前の間・決め台詞後の長さ。
  第20話から：制作シートの §5b（コメント・フォローの仕掛け）と captions.md の固定コメント案（rules §19）。"""
import sys, importlib, csv, os, re
import kb_lines

TAG_RE = re.compile(r"よくあること")
CANON = "深夜は、よくあること"
SKIP = {"END", "RENDER_END", "DUR", "TAIL", "HOOK"}

def eps():
    return [n for n in dir(kb_lines) if re.fullmatch(r"KB\d+N?", n)]

def load(name):
    key = name[2:].lower()
    lines = getattr(kb_lines, name)
    try: tm = importlib.import_module("kb%s_timing" % key)
    except ImportError: tm = None
    end = getattr(tm, "END", None) if tm else None
    if end is None: end = max(l[1] for l in lines) + 1.0
    beats = sorted({round(float(v), 2) for k, v in vars(tm).items()
                    if tm and k.isupper() and k not in SKIP and isinstance(v, (int, float)) and 0 <= v < end}) if tm else []
    return lines, beats, end

def check(name):
    lines, beats, end = load(name)
    issues, info = [], {}
    starts = sorted(l[0] for l in lines)
    ev = sorted(set(beats) | set(round(s, 2) for s in starts) | {0.0})
    info["dur"] = end
    info["first_voice"] = starts[0]
    if starts[0] > 1.0: issues.append("最初の声が %.1f秒（1秒以内に）" % starts[0])
    gaps = [(b - a, a, b) for a, b in zip(ev, ev[1:] + [end])]
    g310 = [g for g in gaps if g[2] > 3 and g[1] < 10]
    info["max_gap_3_10"] = max((g[0] for g in g310), default=0)
    if info["max_gap_3_10"] > 3.0: issues.append("3〜10秒に %.1f秒の空白" % info["max_gap_3_10"])
    big = [g for g in gaps if g[0] > 5.0]
    info["gaps_over5"] = len(big)
    for g in big: issues.append("%.1f〜%.1f秒：%.1f秒なにも起きない" % (g[1], g[2], g[0]))
    longest = 0
    for l in lines:
        for seg in l[2].replace("\\\\N", "\n").replace("\\N", "\n").split("\n"):
            longest = max(longest, len(seg))
            if len(seg) > 14: issues.append("字幕が長い（%d字）：%s" % (len(seg), seg))
    info["longest_sub"] = longest
    tag = [l for l in lines if TAG_RE.search(l[2])]
    if not tag:
        info["tag"] = "なし"; issues.append("決め台詞「%s」がない" % CANON)
    else:
        t = tag[-1]; prev = max([l[1] for l in lines if l[0] < t[0]] or [0])
        info["tag"] = "%.1f秒" % t[0]
        info["tag_pause"] = t[0] - prev
        info["tag_tail"] = end - t[1]
        if t[0] - prev < 0.4: issues.append("決め台詞の直前の間が %.2f秒（0.4〜1.2秒あける）" % (t[0] - prev))
        if end - t[1] > 3.0: issues.append("決め台詞のあとが %.1f秒（3秒以内に）" % (end - t[1]))
        if CANON.replace("、", "").replace("。", "") not in t[2].replace("\\N", "").replace("\\", "").replace("、", "").replace("。", ""):
            issues.append("決め台詞の表記が統一形「%s」と違う：%s" % (CANON, t[2].replace("\\\\N", "")))
    return info, issues

HERE = os.path.dirname(os.path.abspath(__file__))
CONV_FROM = 20                                   # §19 を必須にした最初の話

def section(md, head):
    m = re.search(r"^## %s.*?$(.*?)(?=^## |\Z)" % re.escape(head), md, re.S | re.M)
    return m.group(1) if m else None

def chosen_c(sec):
    """§5b の「コメントの仕掛け：」の行だけ（前の話の記号への言及は数えない）"""
    m = re.search(r"コメントの仕掛け[^：:\n]*[：:]([^\n]*)", sec)
    return re.sub(r"[（(][^）)]*[）)]", "", m.group(1)) if m else ""

def check_conversion(n):
    """rules §19：コメント・フォローの仕掛けが制作シートと captions.md にあるか"""
    iss = []
    p = os.path.join(HERE, "kb_eps", "ep%d.md" % n)
    if not os.path.exists(p): return ["制作シート kb_eps/ep%d.md がない" % n]
    md = open(p, encoding="utf-8").read()
    sec = section(md, "5b")
    if sec is None: return ["制作シートに §5b（コメント・フォローの仕掛け）がない"]
    cs = sorted(set(re.findall(r"\bC[1-6]\b", chosen_c(sec)))); fs = sorted(set(re.findall(r"\bF[1-5]\b", sec)))
    if not cs: iss.append("§5b：コメントの仕掛け（C1〜C6）が選ばれていない")
    if not fs: iss.append("§5b：フォローの仕掛け（F1〜F5）が選ばれていない")
    m = re.search(r"書きそうなコメント[^：:]*[：:](.*)", sec)
    if not m or len([x for x in re.split(r"[／/、「」\n]", m.group(1)) if x.strip()]) < 3:
        iss.append("§5b：視聴者が書きそうなコメントが3つない")
    pp = os.path.join(HERE, "kb_eps", "ep%d.md" % (n - 1))
    if os.path.exists(pp):
        prev = section(open(pp, encoding="utf-8").read(), "5b") or ""
        pc = set(re.findall(r"\bC[1-6]\b", chosen_c(prev)))
        if cs and pc and set(cs) & pc: iss.append("§5b：コメントの仕掛け %s が前の話と同じ" % ",".join(sorted(set(cs) & pc)))
        if pc & {"C1", "C3"}:
            r = re.search(r"前の話の問いの回収[^：:]*[：:](.*)", sec)
            if not r or not r.group(1).strip() or r.group(1).strip().startswith("なし"): iss.append("§5b：前の話の問い（%s）の回収が書かれていない" % ",".join(sorted(pc & {"C1", "C3"})))
    cp = os.path.join(HERE, "captions.md")
    cap = open(cp, encoding="utf-8").read() if os.path.exists(cp) else ""
    m = re.search(r"^## .*第%d話.*?(?=^## |\Z)" % n, cap, re.S | re.M)
    if not m: iss.append("captions.md に第%d話がない" % n)
    else:
        if "固定コメント" not in m.group(0): iss.append("captions.md 第%d話：固定コメント案がない" % n)
        if "返信" not in m.group(0): iss.append("captions.md 第%d話：レイの返信案がない" % n)
    return iss

BATTLE_FROM = 21
RECEIPT_FROM = 25
def check_receipt(n):
    """絶対事項：毎話レシートの演出（第25話から）"""
    p = "make_reel_kb%d.py" % n
    if not os.path.exists(p): return ["make_reel_kb%d.py がない（レシートを確認できない）" % n]
    src = open(p, encoding="utf-8").read()
    need = [("# ---- レシート", "レシートの場面"), ("printer(", "印字の音"), ("合計", "合計の行"), ("深夜2時のコンビニ", "店名の見出し")]
    iss = ["レシート（絶対事項）：%s がない" % lab for key, lab in need if key not in src]
    # 長さ（2026-12-10 ユーザー指摘「レシートのシーンがちょっと短い」）：完成動画での表示 3.5秒以上・全行が出そろってから 2.5秒以上
    m = re.search(r"^RECEIPT_SHOW\s*=\s*\(?\s*([\d.]+)\s*,\s*([\d.]+)", src, re.M)
    if not m: iss.append("レシート（絶対事項）：RECEIPT_SHOW = (表示秒, 全行がそろってからの秒) を make_reel に書いていない")
    elif float(m.group(1)) < 3.5 or float(m.group(2)) < 2.5:
        iss.append("レシート（絶対事項）：表示 %.1f秒／全行そろって %.1f秒（3.5秒・2.5秒以上にする）" % (float(m.group(1)), float(m.group(2))))
    return iss
NEXT_NOTICE_FROM = 25
def check_next_notice(n):
    """絶対事項：次の客の予告に「当てた人は、次の話で紹介します」を出す（第25話から）"""
    p = "make_reel_kb%d.py" % n
    if not os.path.exists(p): return []
    src = open(p, encoding="utf-8").read()
    return [] if "当てた人は、次の話で紹介します" in src else ["予告（絶対事項）：「当てた人は、次の話で紹介します」の表記がない"]
def check_battle(n):
    """絶対事項：毎話バトル（格ゲーUI）を入れる。make_reel_kbNN.py に必須の要素があるか"""
    p = os.path.join(HERE, "make_reel_kb%d.py" % n)
    if not os.path.exists(p): return ["make_reel_kb%d.py がない（バトルUIを確認できない）" % n]
    src = open(p, encoding="utf-8").read()
    need = [("FIGHT", "ROUND／FIGHT（開始の合図）"), ("bar(", "両者のHPバー"), ("の技", "敵の技名"),
            ("接客技", "レイの接客技（技名）"), ("HIT", "HIT数"), ("K.O.", "K.O.")]
    return ["バトル（絶対事項）：%s がない" % lab for key, lab in need if key not in src]

CHARM_FROM = 23                                  # §20（感情の柱・8項目の自己評価）を必須にした最初の話
def pillar(n):
    p = os.path.join(HERE, "kb_eps", "ep%d.md" % n)
    if not os.path.exists(p): return None
    sec = section(open(p, encoding="utf-8").read(), "1.") or ""
    m = re.search(r"感情の柱[^：:\n]*[：:][^\n]*?\b(L[0-2])\b", sec)
    return m.group(1) if m else None
def check_charm(n):
    """rules §20：感情の柱（§1）と、8項目×10点の自己評価（§11b）"""
    iss = []
    p = os.path.join(HERE, "kb_eps", "ep%d.md" % n)
    if not os.path.exists(p): return []
    md = open(p, encoding="utf-8").read()
    pl = pillar(n)
    if not pl: iss.append("§1：感情の柱（L0／L1／L2）が書かれていない（rules §20）")
    elif pillar(n - 1) == pl and pillar(n - 2) == pl: iss.append("§1：感情の柱 %s が3話続いている" % pl)
    sec = section(md, "11b")
    if sec is None: return iss + ["制作シートに §11b（8項目×10点の自己評価）がない（rules §20）"]
    rows = re.findall(r"^\|\s*([1-8])\s*\|[^|]*\|\s*(\d+)\s*\|([^\n]*)$", sec, re.M)
    if len({r[0] for r in rows}) < 8: iss.append("§11b：8項目すべてに点がついていない")
    for k, sc, rest in rows:
        if int(sc) <= 6 and "理由" not in rest and "直" not in rest: iss.append("§11b：項目%sが%s点（6点以下は直すか、直せない理由を書く）" % (k, sc))
    if pl in ("L1", "L2"):
        m = re.search(r"見せたくなる理由[^：:\n]*[：:]\s*(\S[^\n]*)", sec)
        if not m or len(m.group(1)) < 15: iss.append("§11b：L1・L2 の話なのに「見せたくなる理由」（だれが・だれに・どの場面を・なぜ）がない")
    return iss

FOLLOW_FROM = 23                                 # §19 フォロー最優先（F1 毎話・評価17は5点・8項目の7は8点以上）
def check_follow(n):
    iss = []
    p = os.path.join(HERE, "kb_eps", "ep%d.md" % n)
    if not os.path.exists(p): return []
    md = open(p, encoding="utf-8").read()
    sec = section(md, "5b") or ""
    fl = re.search(r"フォローの仕掛け[^：:\n]*[：:]([^\n]*)", sec)
    fs = set(re.findall(r"\bF[1-5]\b", fl.group(1) if fl else ""))
    if "F1" not in fs: iss.append("フォロー最優先：§5b に F1（次の客の具体的な予告）がない")
    if not fs & {"F2", "F5"}: iss.append("フォロー最優先：§5b に F2 か F5 がない")
    m = re.search(r"^\|\s*17\s*\|[^|]*\|\s*(\d+)\s*\|", section(md, "11.") or "", re.M)
    if not m or int(m.group(1)) < 5: iss.append("フォロー最優先：制作前評価17（フォローする理由）が5点でない")
    m = re.search(r"^\|\s*7\s*\|[^|]*\|\s*(\d+)\s*\|", section(md, "11b") or "", re.M)
    if not m or int(m.group(1)) < 8: iss.append("フォロー最優先：§11b 項目7（再訪・フォロー誘発力）が8点未満")
    src = os.path.join(HERE, "make_reel_kb%d.py" % n)
    if os.path.exists(src) and "次の夜" not in open(src, encoding="utf-8").read() and "次の客" not in open(src, encoding="utf-8").read():
        iss.append("フォロー最優先：make_reel_kb%d.py に次の客の予告（「次の夜」「次の客」）の文字がない" % n)
    return iss

def metrics():
    p = os.path.join(os.path.dirname(os.path.abspath(__file__)), "kb_metrics.csv")
    if not os.path.exists(p): return {}
    return {r["ep"]: r for r in csv.DictReader(open(p, encoding="utf-8"))}

if __name__ == "__main__":
    arg = sys.argv[1] if len(sys.argv) > 1 else "all"
    names = eps() if arg == "all" else ["KB" + arg.upper()]
    M = metrics(); bad = 0
    for n in sorted(names, key=lambda s: (int(re.sub(r"\D", "", s)), s)):
        info, iss = check(n)
        num = int(re.sub(r"\D", "", n))
        if num >= CONV_FROM: iss += check_conversion(num)
        if num >= BATTLE_FROM: iss += check_battle(num)
        if num >= RECEIPT_FROM: iss += check_receipt(num)
        if num >= NEXT_NOTICE_FROM: iss += check_next_notice(num)
        if num >= CHARM_FROM: iss += check_charm(num)
        if num >= FOLLOW_FROM: iss += check_follow(num)
        m = M.get(n[2:], {})
        mtxt = ("  実績: %s回 視聴%s/%s秒 (%.0f%%) スキップ%s%%" % (m["views"], m["avg_watch_s"], m["dur_s"],
                100 * float(m["avg_watch_s"]) / float(m["dur_s"]), m["skip_rate"])) if m else ""
        print("== %s  尺%.1f秒  最初の声%.1f秒  3-10秒の最大空白%.1f秒  字幕最長%d字  決め台詞:%s%s"
              % (n, info["dur"], info["first_voice"], info["max_gap_3_10"], info["longest_sub"], info["tag"], mtxt))
        for i in iss: print("   - " + i)
        bad += len(iss)
    sys.exit(0 if arg == "all" or bad == 0 else 1)
