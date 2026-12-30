"""
kb_next.py ― 『深夜2時のコンビニ』の次の話の番号・二重制作の防止・進み具合・作品メタデータ（2026-12-30 二段階運用）

  python3 kb_next.py status          # 最近の話・次に作る話の番号・前の話の予告（次の客）
  python3 kb_next.py check NN        # NN 話が作ってある／作っているなら終了コード 3
  python3 kb_next.py claim           # 次の話を予約（kb_queue/epNN.lock）→ すぐコミット・push（拒まれたら作らない）
  python3 kb_next.py ready NN        # NN 話の確定版に進めるか（kb_queue/epNN_input.json：ドミールの確認）。だめなら 4
  python3 kb_next.py log NN 工程 start|end [メモ]   # 進み具合（kb_queue/progress.jsonl・日本時間）
  python3 kb_next.py progress        # 進み具合の一覧
  python3 kb_next.py meta NN [--status hold|ready_to_publish]   # 保管版のメタデータ kb_queue/epNN.json

二段階（2026-12-30 ドミール経由のユーザー指示）：
  1) 本体（hold）：前の話の本体の描画が終わったら、コメントを待たずに次の話を作る。当てた人は「確認中」・透かし「仮版・公開不可」の
     kb_epNN_hold.mp4（第38話だけは、先に作った kb_epNN.mp4 が保管版）。公開しない。
  2) 確定（finalize）：ドミールが確認ずみのデータ（kb_queue/epNN_input.json）を渡したら、python3 kb_finalize.py NN --platform 媒体 で、
     描いた絵を使いなおして名前・字幕・声だけ差し替え、QC して kb_epNN_final_<媒体>.mp4 と kb_queue/epNN_final_<媒体>.json を出す。
     未確認の媒体（TikTok など）は作らない。「未確認」は「なし」ではない。投稿はドミール（Claude は投稿しない）。
二重制作の防ぎ方：git の kb_epNN.mp4／kb_epNN_hold.mp4／kb_eps/epNN.md／kb_lines.KBNN／kb_queue/epNN.lock・.json のどれかがあれば作らない。
"""
import os, re, sys, json, subprocess, hashlib, datetime

HERE = os.path.dirname(os.path.abspath(__file__))
Q = os.environ.get("KB_QUEUE") or os.path.join(HERE, "kb_queue")   # テストのときだけ KB_QUEUE で別の場所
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
    if os.path.exists(os.path.join(HERE, "kb_ep%d_hold.mp4" % n)): t.append("kb_ep%d_hold.mp4 がある" % n)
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
PLATFORM_NAME = {"instagram": "Instagram", "youtube": "YouTube", "tiktok": "TikTok"}
def load_input(n):
    """(入力, 問題のリスト)。kb_queue/epNN_input.json（ドミールが各媒体の公式コメントと BOOTH を確認したもの・形は INPUT_TEMPLATE.json）。
    問題がなくても、確認できたのは platforms[...].status が confirmed の媒体だけ（未確認の媒体は「なし」ではない）"""
    p = os.path.join(Q, "ep%d_input.json" % n)
    if not os.path.exists(p): return None, ["kb_queue/ep%d_input.json がない（ドミールの確認待ち＝未確認）" % n]
    try: d = json.load(open(p, encoding="utf-8"))
    except Exception as e: return None, ["kb_queue/ep%d_input.json が読めない：%s" % (n, e)]
    iss = []
    if d.get("episode") != n: iss.append("episode が %d ではない" % n)
    if not d.get("checked_by"): iss.append("checked_by（確認した人）がない")
    if not d.get("checked_at"): iss.append("checked_at（確認した日時）がない")
    pl = d.get("platforms")
    if not isinstance(pl, dict): iss.append("platforms がない（媒体ごとに status と winners）")
    else:
        for x in PLATFORMS:
            v = pl.get(x)
            if not isinstance(v, dict) or v.get("status") not in ("confirmed", "unconfirmed"):
                iss.append("platforms.%s.status が confirmed／unconfirmed でない" % x)
            elif v["status"] == "confirmed" and not isinstance(v.get("winners"), list):
                iss.append("platforms.%s.winners がリストでない（いなければ []）" % x)
    if not isinstance(d.get("supporters"), list): iss.append("supporters がリストでない")
    if d.get("supporters_confirmed") is not True: iss.append("supporters_confirmed が true でない（未確認）")
    return d, iss

def confirmed(d):
    return [x for x in PLATFORMS if (d.get("platforms") or {}).get(x, {}).get("status") == "confirmed"]

def names(n):
    d, iss = load_input(n)
    if iss: return {"status": "未確認", "winners": None, "supporters": None, "problems": iss}
    ok = confirmed(d)
    return {"status": "確認ずみ（%s）" % "・".join(PLATFORM_NAME[x] for x in ok) if ok else "未確認",
            "platforms": {x: d["platforms"][x] for x in PLATFORMS},
            "unconfirmed": [x for x in PLATFORMS if x not in ok],
            "supporters": d["supporters"], "requests": d.get("requests", []), "trends": d.get("trends", []),
            "source": "%s（%s）" % (d["checked_by"], d["checked_at"])}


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
    elif cmd == "ready":   # NN 話の確定版（finalize）に進めるか：入力がそろい、確認ずみの媒体があるか
        n = int(sys.argv[2]) if len(sys.argv) > 2 else next_no() - 1
        d, iss = load_input(n)
        ok = confirmed(d) if d and not iss else []
        print("第%d話の確定用の入力：" % n + ("そろっている（確認ずみ：%s／未確認：%s）" % ("・".join(ok) or "なし", "・".join(x for x in PLATFORMS if x not in ok) or "なし") if not iss else "そろっていない → 確定版は作らない（保管版のまま）"))
        for x in iss: print("  -", x)
        sys.exit(0 if (not iss and ok) else 4)
    elif cmd == "log":     # 進み具合の記録：log NN 工程 start|end [メモ]
        n, stage, ev = int(sys.argv[2]), sys.argv[3], sys.argv[4]
        os.makedirs(Q, exist_ok=True)
        rec = {"episode": n, "stage": stage, "event": ev, "note": " ".join(sys.argv[5:]),
               "at_jst": datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(timespec="seconds")}
        open(os.path.join(Q, "progress.jsonl"), "a", encoding="utf-8").write(json.dumps(rec, ensure_ascii=False) + "\n")
        print(rec["at_jst"], n, stage, ev, rec["note"])
    elif cmd == "progress":
        p = os.path.join(Q, "progress.jsonl")
        for l in (open(p, encoding="utf-8") if os.path.exists(p) else []):
            r = json.loads(l); print(r["at_jst"], "第%d話" % r["episode"], r["stage"], r["event"], r["note"])
    elif cmd == "claim":
        n = next_no(); t = traces(n)
        if t: print("第%d話はすでにある：%s" % (n, t)); sys.exit(3)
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
