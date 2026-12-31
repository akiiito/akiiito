"""同じフォルダ（同じ話・同じ種類）の中で、SHA256＋バイト比較で完全一致した PNG をハードリンクでまとめる。
  python3 dedup_frames.py manifest OUT.tsv DIR...     全 PNG の path / sha256 / size / inode / nlink を記録
  python3 dedup_frames.py plan MANIFEST.tsv           dry-run（何をまとめるか・空く見込み）
  python3 dedup_frames.py apply MANIFEST.tsv DIR [--limit N]   実行（1フォルダずつ）→ 直後にそのフォルダの全パスを再照合
  python3 dedup_frames.py verify MANIFEST.tsv DIR...  全パスの sha256 が manifest と一致するか
消さない：置き換えるのは「中身が完全に同じ」と確認できたファイルのパスだけ（os.link で一時名 → os.replace で原子的に）。"""
import os, sys, hashlib, filecmp, collections
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""): h.update(b)
    return h.hexdigest()
def pngs(d): return sorted(os.path.join(d, f) for f in os.listdir(d) if f.endswith(".png") and f[:-4].isdigit())
def load(m):
    r = {}
    for l in open(m):
        p, h, sz, ino, nl = l.rstrip("\n").split("\t"); r[p] = (h, int(sz), int(ino), int(nl))
    return r
cmd = sys.argv[1]
if cmd == "manifest":
    with open(sys.argv[2], "w") as o:
        for d in sys.argv[3:]:
            for p in pngs(d):
                s = os.stat(p); o.write("%s\t%s\t%d\t%d\t%d\n" % (p, sha(p), s.st_size, s.st_ino, s.st_nlink))
elif cmd == "plan":
    M = load(sys.argv[2]); by = collections.defaultdict(lambda: collections.defaultdict(list))
    for p, v in M.items(): by[os.path.dirname(p)][v[0]].append(p)
    tot_n = tot_b = 0
    for d in sorted(by):
        n = b = 0; multi = 0
        for h, ps in by[d].items():
            ps.sort(); ino0 = M[ps[0]][2]
            for p in ps[1:]:
                if M[p][2] != ino0: n += 1; b += M[p][1] if M[p][3] == 1 else 0
            if any(M[p][3] > 1 for p in ps): multi += 1
        print("%-22s files=%4d unique=%4d link_targets=%4d free≈%.2fGB already_multilinked_groups=%d" % (d, sum(len(v) for v in by[d].values()), len(by[d]), n, b / 1e9, multi))
        tot_n += n; tot_b += b
    print("TOTAL link_targets=%d free≈%.2fGB" % (tot_n, tot_b / 1e9))
elif cmd == "apply":
    M = load(sys.argv[2]); d = sys.argv[3]; lim = int(sys.argv[sys.argv.index("--limit") + 1]) if "--limit" in sys.argv else None
    groups = collections.defaultdict(list)
    for p, v in M.items():
        if os.path.dirname(p) == d: groups[v[0]].append(p)
    done = skip = 0; errs = []
    for h, ps in sorted(groups.items(), key=lambda kv: sorted(kv[1])[0]):
        ps.sort(); c = ps[0]
        for p in ps[1:]:
            if lim is not None and done >= lim: break
            try:
                sc, sp = os.stat(c), os.stat(p)
                if sc.st_ino == sp.st_ino: skip += 1; continue
                if sha(c) != h or sha(p) != h or M[p][0] != h: errs.append((p, "sha不一致（manifest以降に変わった）")); continue
                if not filecmp.cmp(c, p, shallow=False): errs.append((p, "バイト比較で不一致")); continue
                tmp = p + ".hl_tmp"
                if os.path.lexists(tmp): errs.append((p, "一時名がすでにある")); continue
                os.link(c, tmp)
                if os.stat(tmp).st_ino != sc.st_ino or sha(tmp) != h: os.unlink(tmp); errs.append((p, "一時リンクの確認に失敗")); continue
                os.replace(tmp, p)
                if sha(p) != h or os.stat(p).st_ino != sc.st_ino: errs.append((p, "置換後の確認に失敗")); continue
                done += 1
            except Exception as e: errs.append((p, repr(e)))
    print("%s linked=%d already=%d errors=%d" % (d, done, skip, len(errs)))
    for e in errs: print("ERR", *e)
elif cmd == "verify":
    M = load(sys.argv[2]); bad = 0; n = 0
    for d in sys.argv[3:]:
        ps = pngs(d); want = sorted(p for p in M if os.path.dirname(p) == d)
        if ps != want: print("パスの一覧が違う", d, len(ps), len(want)); bad += 1
        for p in want:
            n += 1
            if not os.path.exists(p) or sha(p) != M[p][0]: print("BAD", p); bad += 1
        stray = [f for f in os.listdir(d) if f.endswith(".hl_tmp")]
        if stray: print("一時ファイルが残っている", d, stray[:3]); bad += 1
    print("verify files=%d bad=%d" % (n, bad))
