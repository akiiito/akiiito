"""深夜2時のコンビニ：台本・タイミングの自動チェック（制作前の品質管理）。
使い方:  python3 kb_check.py 12      … 第12話だけ
         python3 kb_check.py all     … 全話＋実績（kb_metrics.csv）と並べる
見るところ（kb_production_rules.md の「数値ルール」と対応）:
  最初の声/文字が出る時刻、3〜10秒の空白、5秒を超える空白、字幕1行の長さ、
  決め台詞の有無・直前の間・決め台詞後の長さ。"""
import sys, importlib, csv, os, re
import kb_lines

TAG_RE = re.compile(r"よくあること")
CANON = "深夜には、よくあること。"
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
        m = M.get(n[2:], {})
        mtxt = ("  実績: %s回 視聴%s/%s秒 (%.0f%%) スキップ%s%%" % (m["views"], m["avg_watch_s"], m["dur_s"],
                100 * float(m["avg_watch_s"]) / float(m["dur_s"]), m["skip_rate"])) if m else ""
        print("== %s  尺%.1f秒  最初の声%.1f秒  3-10秒の最大空白%.1f秒  字幕最長%d字  決め台詞:%s%s"
              % (n, info["dur"], info["first_voice"], info["max_gap_3_10"], info["longest_sub"], info["tag"], mtxt))
        for i in iss: print("   - " + i)
        bad += len(iss)
    sys.exit(0 if arg == "all" or bad == 0 else 1)
