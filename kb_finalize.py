"""
kb_finalize.py ― 保管版（hold）から、媒体別の公開できる確定版を作る（絵は描きなおさない。名前・字幕・声だけ差し替え）

  python3 kb_finalize.py NN --platform instagram|youtube|tiktok   # kb_epNN_final_<媒体>.mp4 ＋ kb_queue/epNN_final_<媒体>.json
  python3 kb_finalize.py NN --hold                                # 仮版（当てた人：確認中・透かし「仮版・公開不可」）kb_epNN_hold.mp4
  python3 kb_finalize.py NN --platform instagram --dry-run        # 何を入れるかだけ表示

入力：kb_queue/epNN_input.json（ドミールが確認したもの。形は kb_queue/INPUT_TEMPLATE.json）。
止まる時（終了コード 4）：入力がない・足りない／その媒体が unconfirmed／支援者が未確認。未確認を「なし」にしない。
同じ内容（名前・支援者・出どころ）の確定版がほかの媒体ですでにできていれば、作りなおさずに写す（数秒）。
QC：解像度 1080x1920・尺（止めがあれば +1.6秒）・ラウドネス -15〜-13 LUFS・字幕に名前が入っているか・「確認中」「仮版」が入っていないか・
    kb_check.py。目で見るための確認画像 kb_queue/epNN_final_<媒体>_check.png も書く。投稿はしない（ドミール）。
"""
import os, sys, json, subprocess, shutil, hashlib, datetime, re
import kb_next as KN

HERE = os.path.dirname(os.path.abspath(__file__))
PY = "/tmp/claude-0/-home-user-akiiito/d0fa9e40-b6b7-5dbc-898d-de3863fd2cf2/scratchpad/tts/bin/python"
JST = datetime.timezone(datetime.timedelta(hours=9))


def now(): return datetime.datetime.now(JST).isoformat(timespec="seconds")


def run_reel(n, env, voice):
    e = dict(os.environ, **env)
    if voice:
        for k in range(3):   # 声の途中に無音（GAP）が出たら作りなおす
            r = subprocess.run([PY, "make_reel_kb%d.py" % n, "--voice"], cwd=HERE, env=e, capture_output=True, text=True)
            if r.returncode != 0: sys.exit("声を作れなかった：\n" + r.stdout[-2000:] + r.stderr[-2000:])
            if "GAP なし" in r.stdout: break
            print("GAP あり → 作りなおし", k + 1)
        else: sys.exit("声の GAP が3回とも消えなかった：人が見る")
    r = subprocess.run([PY, "make_reel_kb%d.py" % n], cwd=HERE, env=e, capture_output=True, text=True)
    if r.returncode != 0: sys.exit("動画を作れなかった：\n" + r.stdout[-2000:] + r.stderr[-2000:])


def card_late(n):
    import importlib; return bool(getattr(importlib.import_module("kb%d_timing" % n), "CARD_LATE", False))
def hold_of(n, names):   # 止めの秒数：第40話まで＝当てた人ありで冒頭1.6秒／第41話〜＝答えのカードをオチの後で必ず止める
    import importlib; TM = importlib.import_module("kb%d_timing" % n)
    if getattr(TM, "CARD_LATE", False): return (TM.CARD_HOLD_WIN if names else TM.CARD_HOLD_NONE) + getattr(TM, "CHOICE_HOLD", 0.0)   # 第42話〜：2択の止めも足す
    return 1.6 if names else 0.0
def qc(n, mp4, ass, expect_names, hold_sec, pending):
    info = KN.probe(mp4); res = {"probe": info, "problems": []}
    base = None
    import importlib; TM = importlib.import_module("kb%d_timing" % n); base = TM.END
    if (info["width"], info["height"]) != (1080, 1920): res["problems"].append("解像度が 1080x1920 でない")
    if abs(info["duration_sec"] - (base + hold_sec)) > 0.1: res["problems"].append("尺 %.2f 秒（期待 %.2f）" % (info["duration_sec"], base + hold_sec))
    if info["integrated_lufs"] is None or not (-15.0 <= info["integrated_lufs"] <= -13.0): res["problems"].append("ラウドネス %s" % info["integrated_lufs"])
    a = open(ass, encoding="utf-8").read()
    for nm in expect_names:
        if nm not in a and not os.path.exists(os.path.join(HERE, "kb%d_name_%s.png" % (n, os.path.basename(mp4)[len("kb_ep%d_" % n):-4]))):
            res["problems"].append("字幕に名前「%s」がない" % nm)
    if not pending and ("確認中" in a or "仮版" in a): res["problems"].append("確定版に「確認中／仮版」が残っている")
    if pending and "仮版・公開不可" not in a: res["problems"].append("仮版の透かしがない")
    if not pending and ("当てた人（" in a or "当てた人：なし" in a) and os.environ.get("KB_SCOPE_PARTIAL") == "1":
        res["problems"].append("未確認の媒体があるのに「当てた人…なし」が出ている")
    if "当てた人は、次の話で紹介します" not in a: res["problems"].append("予告の最後の行がない")
    r = subprocess.run(["python3", "kb_check.py", str(n)], cwd=HERE, capture_output=True, text=True)
    warn = [l.strip() for l in r.stdout.splitlines() if l.strip().startswith("- ")]
    if warn: res["problems"] += ["kb_check：" + w for w in warn]
    # 目で見る確認画像：名前のカード（2.4秒＋止め）・最後の予告
    png = os.path.join(KN.Q, "ep%d_%s_check.png" % (n, os.path.basename(mp4)[len("kb_ep%d_" % n):-4]))
    ts = [0.3, 2.6 + hold_sec, 5.0 + hold_sec, base + hold_sec - 0.4]
    if getattr(TM, "CARD_LATE", False):   # 冒頭・問題の字幕・（2択）・答えのカード・予告
        ch = getattr(TM, "CHOICE_HOLD", 0.0)
        ts = [0.3, 2.6] + ([TM.CHOICE + ch - 0.3] if ch else []) + [TM.CARD_AT + hold_sec - 0.3, base + hold_sec - 0.4]
    tiles = []
    for t in ts:
        o = png + ".%.1f.png" % t
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-ss", "%.2f" % t, "-i", mp4, "-frames:v", "1", "-vf", "scale=360:640", o], check=True)
        tiles.append(o)
    subprocess.run(["ffmpeg", "-v", "error", "-y"] + sum([["-i", t] for t in tiles], []) + ["-filter_complex", "hstack=inputs=%d" % len(tiles), png], check=True)
    for t in tiles: os.remove(t)
    res["check_image"] = os.path.relpath(png, HERE); res["check_times"] = ts
    return res


def main():
    n = int(sys.argv[1]); hold = "--hold" in sys.argv
    plat = sys.argv[sys.argv.index("--platform") + 1] if "--platform" in sys.argv else None
    if not hold and plat not in KN.PLATFORMS: sys.exit(__doc__)
    K = "KB%d" % n
    if hold:
        env = {K + "_WINNERS": "未確認", K + "_SUPPORT": "", K + "_WIN_SCOPE": "", K + "_OUT": "hold"}
        names, sup, scope, voice, out = [], [], "", False, "hold"
    else:
        d, iss = KN.load_input(n)
        if iss: print("入力がそろっていない → 作らない：", iss); sys.exit(4)
        ok = KN.confirmed(d)
        if plat not in ok: print("%s は未確認 → この媒体の確定版は作らない（「なし」にしない）" % plat); sys.exit(4)
        if d.get("winners_display", "all_confirmed") == "platform": src = [plat]
        else: src = ok
        names = []
        for x in src:
            for w in d["platforms"][x]["winners"]:
                if w not in names: names.append(w)
        sup = d["supporters"]
        unconf = [x for x in KN.PLATFORMS if x not in ok]
        scope = "・".join(KN.PLATFORM_NAME[x] for x in src) if (unconf or src != list(KN.PLATFORMS)) else ""
        wsrc = [x for x in src if d["platforms"][x].get("winners")]
        if names and not unconf and len(wsrc) < len(src):   # 全媒体確認ずみで、正解者は一部の媒体だけ → どの媒体のコメントかを出す（2026-12-30 ドミール指示）
            scope = "・".join(KN.PLATFORM_NAME[x] for x in wsrc) + " のコメント"
        out = ("test_" if os.environ.get("KB_QUEUE") else "") + "final_" + plat; voice = bool(names) or card_late(n)   # 答えのカードをオチの後で止める話（第41話〜）は、止めで声の時刻がずれるので毎回作る。 テスト（KB_QUEUE）は test_ をつけて、本物と混ぜない
        os.environ["KB_SCOPE_PARTIAL"] = "1" if scope else "0"
        env = {K + "_WINNERS": "／".join(names) if names else "なし", K + "_SUPPORT": "／".join(sup), K + "_WIN_SCOPE": scope, K + "_OUT": out}
        neutral = d.get("none_display") == "neutral" or bool(scope)   # 正解者なしのとき「当てた人：なし」を出さない
        env[K + "_NEUTRAL"] = "1" if neutral else "0"
        if neutral: os.environ["KB_SCOPE_PARTIAL"] = "1"
    print("第%d話 %s：当てた人=%s／応援=%s／出どころ=%s" % (n, out, env[K + "_WINNERS"], env[K + "_SUPPORT"] or "（なし）", scope or "全媒体"))
    if "--dry-run" in sys.argv: return
    mp4 = os.path.join(HERE, "kb_ep%d_%s.mp4" % (n, out)); ass = os.path.join(HERE, "kb%d_ui_%s.ass" % (n, out))
    t0 = now(); KN_log = lambda ev, note="": subprocess.run(["python3", "kb_next.py", "log", str(n), out, ev, note], cwd=HERE)
    KN_log("start", env[K + "_WINNERS"])
    def norm_key(k):   # 正解者なし＋中立表示なら、確認した媒体の範囲は画面に出ないので同じ中身
        k = json.loads(k) if isinstance(k, str) else k
        if k and k[0] == "なし" and (k[2] or (len(k) > 3 and k[3])): return json.dumps(["なし", k[1], "neutral"], ensure_ascii=False)
        return json.dumps(k[:3], ensure_ascii=False)
    key = norm_key([env[K + "_WINNERS"], env[K + "_SUPPORT"], scope, env.get(K + "_NEUTRAL") == "1"])
    same = None
    if not hold:
        for x in KN.PLATFORMS:
            pre = out[:-len("final_" + plat)]
            j = os.path.join(KN.Q, "ep%d_%sfinal_%s.json" % (n, pre, x))
            if x != plat and os.path.exists(j) and norm_key(json.load(open(j, encoding="utf-8")).get("build_key") or "[]") == key: same = pre + "final_" + x; break
    if same:   # 同じ中身：作りなおさずに写す
        shutil.copy(os.path.join(HERE, "kb_ep%d_%s.mp4" % (n, same)), mp4)
        shutil.copy(os.path.join(HERE, "kb%d_ui_%s.ass" % (n, same)), ass)
        npng = os.path.join(HERE, "kb%d_name_%s.png" % (n, same))
        if os.path.exists(npng): shutil.copy(npng, os.path.join(HERE, "kb%d_name_%s.png" % (n, out)))
    else:
        run_reel(n, env, voice)
    q = qc(n, mp4, ass, names + sup, hold_of(n, names), hold)
    base = json.load(open(os.path.join(KN.Q, "ep%d.json" % n), encoding="utf-8")) if os.path.exists(os.path.join(KN.Q, "ep%d.json" % n)) else {}
    meta = {k: base.get(k) for k in ("series", "account", "episode", "title", "type", "pillar", "synopsis", "previous_preview_answer", "next_preview", "post_text", "pinned_comment", "audio")}
    d = None if hold else KN.load_input(n)[0]
    meta.update({
        "version": out, "platform": plat, "output_file": os.path.basename(mp4), "sha256": KN.sha256(mp4), **q["probe"],
        "winners_shown": names if not hold else "確認中（未確認）", "supporters_shown": sup, "winners_scope": scope or ("全媒体" if not hold else None),
        "platform_status": ({x: d["platforms"][x]["status"] for x in KN.PLATFORMS} if d else {x: "unconfirmed" for x in KN.PLATFORMS}),
        "input_source": ("%s（%s）" % (d["checked_by"], d["checked_at"])) if d else None,
        "publishable": (not hold) and not q["problems"],
        "qc_problems": q["problems"], "check_image": q["check_image"], "build_key": key, "copied_from": same,
        "started_at_jst": t0, "finished_at_jst": now(),
        "note": "仮版・公開不可（当てた人・応援が未確認）" if hold else "確認ずみの媒体だけの確定版。投稿はドミール（Claude は投稿しない）",
    })
    j = os.path.join(KN.Q, "ep%d_%s.json" % (n, out))
    json.dump(meta, open(j, "w", encoding="utf-8"), ensure_ascii=False, indent=1)
    KN_log("end", "publishable=%s problems=%d" % (meta["publishable"], len(q["problems"])))
    print("wrote", os.path.basename(mp4), os.path.relpath(j, HERE), "publishable=%s" % meta["publishable"])
    for p in q["problems"]: print("  QC:", p)
    sys.exit(0 if (hold or meta["publishable"]) else 5)


if __name__ == "__main__":
    main()
