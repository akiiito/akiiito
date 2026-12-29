"""
kb_next.py ― 『深夜2時のコンビニ』の「次に作る話」を決め、同じ話を二度作らないための道具（毎日の自動制作用）

  python3 kb_next.py status          # 作った話の一覧・次の話の番号・前の話の予告（次の客）を表示
  python3 kb_next.py ready           # 次の話の入力（kb_queue/epNN_input.json：ドミールが確認したコメント・BOOTH・要望）がそろっているか。なければ終了コード 4
  python3 kb_next.py claim           # 次の話を「制作中」として予約（kb_queue/epNN.lock）。すでにあれば 3、入力がそろっていなければ 4 で止まる
  python3 kb_next.py check NN        # NN 話が作ってあれば 3、なければ 0（自動制作の最初に必ず使う）
  python3 kb_next.py meta NN [--status hold|ready_to_publish]   # 完成した NN 話の作品メタデータ kb_queue/epNN.json（SHA-256・尺・ラウドネスつき）

二重制作の防ぎ方：次のどれか1つでもあれば「作ってある（または作っている）」とみなす。
  1) git に kb_epNN.mp4 がある  2) kb_eps/epNN.md がある  3) kb_lines.py に KBNN がある  4) kb_queue/epNN.lock か kb_queue/epNN.json がある
  claim のあと、lock をすぐコミットして push する。push が拒まれたら（別のセッションが先に予約した）、作らずに止める。
当てた人・応援してくれた人・取り入れたい要望：kb_queue/epNN_input.json（別担当ドミールが Instagram・YouTube・TikTok の
  全コメントと BOOTH を確認して渡したもの）だけを使う。**データがないのは「なし」ではなく「未確認」**。未確認のあいだは新作を始めない（名前を作らない）。
  入力の形は kb_queue/INPUT_TEMPLATE.json。winners が [] で winners_confirmed が true のときだけ「当てた人：なし」と出してよい。
"""
import os, re, sys, json, subprocess, hashlib, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
Q = os.path.join(HERE, "kb_queue")
CAP = os.path.join(HERE, "captions.md")


def git_files():
    out = subprocess.run(["git", "ls-files"], cwd=HERE, capture_output=True, text=True).stdout
    return set(out.split("\n"))


def episodes():
    """captions.md の見出しから、作った話の番号・タイトル・ファイル名"""
    eps = {}
    for line in open(CAP, encoding="utf-8"):
        m = re.match(r"^## 深夜2時のコンビニ.*?第(\d+)話[^「]*「([^」]+)」（(kb_ep[\w.]+\.mp4)）", line)
        if m:
            n = int(m.group(1))
            eps.setdefault(n, {"no": n, "title": m.group(2), "file": m.group(3)})
    return eps


def traces(n):
    """n 話がすでにある（作った・作っている）しるし"""
    t = []
    if "kb_ep%d.mp4" % n in git_files(): t.append("git に kb_ep%d.mp4" % n)
    if os.path.exists(os.path.join(HERE, "kb_ep%d.mp4" % n)): t.append("kb_ep%d.mp4 がある" % n)
    if os.path.exists(os.path.join(HERE, "kb_eps", "ep%d.md" % n)): t.append("kb_eps/ep%d.md" % n)
    if re.search(r"^KB%d = \[" % n, open(os.path.join(HERE, "kb_lines.py"), encoding="utf-8").read(), re.M): t.append("kb_lines.KB%d" % n)
    for ext in ("lock", "json"):
        if os.path.exists(os.path.join(Q, "ep%d.%s" % (n, ext))): t.append("kb_queue/ep%d.%s" % (n, ext))
    return t


def next_no():
    done = [n for n in range(1, 1000) if traces(n)]
    return (max(done) + 1) if done else 1


def caption_block(n):
    txt = open(CAP, encoding="utf-8").read()
    m = re.search(r"^## 深夜2時のコンビニ[^\n]*?第%d話[^\n]*\n(.*?)(?=^## |\Z)" % n, txt, re.M | re.S)
    return m.group(0) if m else ""


def preview_of(n):
    """n 話の最後の予告（次の客）。captions.md の「次の夜――…」の行"""
    m = re.search(r"次の夜――([^\n]+)", caption_block(n))
    return m.group(1).strip() if m else None


PLATFORMS = ("instagram", "youtube", "tiktok")
def load_input(n):
    """(入力, 問題のリスト)。問題がなければ、制作を始めてよい"""
    p = os.path.join(Q, "ep%d_input.json" % n)
    if not os.path.exists(p): return None, ["kb_queue/ep%d_input.json がない（ドミールの確認待ち＝未確認）" % n]
    try: d = json.load(open(p, encoding="utf-8"))
    except Exception as e: return None, ["kb_queue/ep%d_input.json が読めない：%s" % (n, e)]
    iss = []
    if d.get("episode") != n: iss.append("episode が %d ではない" % n)
    if not d.get("checked_by"): iss.append("checked_by（確認した人）がない")
    if not d.get("checked_at"): iss.append("checked_at（確認した日時）がない")
    miss = [x for x in PLATFORMS if x not in (d.get("platforms_checked") or [])]
    if miss: iss.append("確認していない場所：" + "・".join(miss))
    for k in ("winners", "supporters"):
        if not isinstance(d.get(k), list): iss.append("%s がリストでない" % k)
        if d.get(k + "_confirmed") is not True: iss.append("%s_confirmed が true でない（未確認）" % k)
    return d, iss

def names(n):
    d, iss = load_input(n)
    if iss: return {"status": "未確認", "winners": None, "supporters": None, "problems": iss}
    return {"status": "確認ずみ", "winners": d["winners"], "supporters": d["supporters"],
            "requests": d.get("requests", []), "trends": d.get("trends", []), "source": "%s（%s）" % (d["checked_by"], d["checked_at"])}


def probe(mp4):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,width,height,r_frame_rate:format=duration",
                        "-of", "json", mp4], capture_output=True, text=True)
    d = json.loads(r.stdout or "{}")
    v = [s for s in d.get("streams", []) if s.get("codec_type") == "video"]
    a = [s for s in d.get("streams", []) if s.get("codec_type") == "audio"]
    lufs = None
    r2 = subprocess.run(["ffmpeg", "-nostats", "-i", mp4, "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", r2.stderr)
    if m: lufs = float(m[-1])
    return {"duration_sec": round(float(d.get("format", {}).get("duration", 0)), 2),
            "width": v[0]["width"] if v else None, "height": v[0]["height"] if v else None,
            "fps": v[0]["r_frame_rate"] if v else None, "has_audio": bool(a), "integrated_lufs": lufs}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()


def meta(n, status="hold"):
    eps = episodes()
    if n not in eps: sys.exit("captions.md に第%d話の見出しがない" % n)
    e = eps[n]; mp4 = os.path.join(HERE, e["file"])
    if not os.path.exists(mp4): sys.exit("%s がない" % e["file"])
    sheet = open(os.path.join(HERE, "kb_eps", "ep%d.md" % n), encoding="utf-8").read()
    m = re.search(r"\*\*採用：[A-E]\*\*。([^\n]+)", sheet)
    synopsis = m.group(1).strip() if m else None
    mt = re.search(r"\*\*([A-G] [^*]+)\*\*（第", sheet)
    mp = re.search(r"感情の柱[^：\n]*：(L[0-2])", sheet)
    blk = caption_block(n)
    post = blk.split("\n", 4)[-1].split("\n固定コメント案")[0].strip() if blk else None
    pin = re.search(r"固定コメント案：\n(.*?)\n\n", blk, re.S)
    nm = names(n)
    info = probe(mp4)
    d = {
        "series": "深夜2時のコンビニ ―異形接客マニュアル―", "account": "へんな世界。",
        "episode": n, "title": e["title"], "type": mt.group(1).strip() if mt else None, "pillar": mp.group(1) if mp else None,
        "synopsis": synopsis,
        "previous_preview_answer": preview_of(n - 1),
        "next_preview": preview_of(n),
        "output_file": e["file"], "sha256": sha256(mp4), **info,
        "names": nm,
        "post_text": post, "pinned_comment": pin.group(1).strip() if pin else None,
        "audio": "声：AivisSpeech（まお / M1 / ほか captions.md の記載どおり）。効果音・BGM はスクリプトで合成（第三者の楽曲なし）",
        "status": status,   # hold＝保管（公開しない）／ready_to_publish＝公開してよい（決めるのはユーザー）。投稿は別担当
        "created_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
    }
    os.makedirs(Q, exist_ok=True)
    out = os.path.join(Q, "ep%d.json" % n)
    json.dump(d, open(out, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    lk = os.path.join(Q, "ep%d.lock" % n)
    if os.path.exists(lk): os.remove(lk)
    print("wrote", out)


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else "status"
    if cmd == "status":
        eps = episodes()
        for n in sorted(eps)[-5:]: print("第%d話「%s」 %s" % (n, eps[n]["title"], eps[n]["file"]))
        nx = next_no()
        print("次に作る話：第%d話" % nx)
        print("前の話（第%d話）の予告：%s" % (nx - 1, preview_of(nx - 1)))
        print("当てた人・応援：", names(nx))
    elif cmd == "check":
        n = int(sys.argv[2]); t = traces(n)
        print("第%d話：" % n + ("作ってある／作っている → 作らない（%s）" % "・".join(t) if t else "未制作"))
        sys.exit(3 if t else 0)
    elif cmd == "ready":
        n = next_no(); _, iss = load_input(n)
        print("第%d話の入力：" % n + ("そろっている" if not iss else "そろっていない → 新作を始めない"))
        for x in iss: print("  -", x)
        sys.exit(4 if iss else 0)
    elif cmd == "claim":
        n = next_no(); t = traces(n)
        if t: print("第%d話はすでにある：%s" % (n, t)); sys.exit(3)
        _, iss = load_input(n)
        if iss: print("第%d話の入力がそろっていない（未確認）→ 始めない：%s" % (n, iss)); sys.exit(4)
        os.makedirs(Q, exist_ok=True)
        json.dump({"episode": n, "claimed_at": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"),
                   "previous_preview": preview_of(n - 1)}, open(os.path.join(Q, "ep%d.lock" % n), "w", encoding="utf-8"), ensure_ascii=False)
        print(n)
    elif cmd == "meta":
        st = sys.argv[sys.argv.index("--status") + 1] if "--status" in sys.argv else "hold"
        assert st in ("hold", "ready_to_publish"), st
        meta(int(sys.argv[2]), st)
    else:
        sys.exit(__doc__)


if __name__ == "__main__":
    main()
