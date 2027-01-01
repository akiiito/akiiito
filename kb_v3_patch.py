"""第48話以降の v3 描画スクリプトを作る（2027-01-02 本人の修正指示）：create_kbNN.py → create_kbNNv3.py（原本は変えない）
- 店内ルールの看板（当店の物理法則）：光らない画像＋弱い発光で白く飛んでいた → 画像の色そのままで光る材質（kb6_store.etex）
- 照明：青緑の天井＋暖色のレジ（第53話と同じ値）・リムを強く
- テンポ：衝突の揺れを強く・衝突の瞬間にスナップズーム（一瞬寄って戻る）・動きを3コマ止める
使い方: python3 kb_v3_patch.py 48"""
import re, sys
n = sys.argv[1]
s = open("create_kb%s.py" % n, encoding="utf-8").read()
def rep(a, b, must=True):
    global s
    if a not in s:
        assert not must, a[:80]; return False
    s = s.replace(a, b, 1); return True
rep('"frames_KB%s" + (' % n, '"frames_KB%sv3" + (' % n)
rep("def blob(name, r):", '''# v3：店内ルールの看板を、画像の色そのままで光る材質に（白く飛ばない）
PMAT = ST.etex("poster_v3", A("kb6_poster.png"), 0.85)
for _nm in ("poster", "poster2"):
    _o = bpy.data.objects.get(_nm)
    if _o: _o.data.materials.clear(); _o.data.materials.append(PMAT)
def blob(name, r):''')
if "0.72, 0.95, 0.93" not in s:
    rep("        CANDL.data.energy = 0\n", '''        for o in CEIL: o.data.color = (0.72, 0.95, 0.93); o.data.energy = 62            # v3：青緑の店内
        CANDL.data.energy = 55; CANDL.data.color = (1.0, 0.66, 0.35); CANDL.location = V((1.5, 2.9, 1.9))   # v3：暖色のレジ
''', must=False)
s = re.sub(r"(RIM\.data\.energy = )", r"\1 1.3 * ", s, count=1)
m = re.search(r"\nHITS = \[(.*?)\]\n", s)
if m:
    s = s.replace(m.group(0), m.group(0) + "HITS = [(a_, g_ * 2.5, d_) for a_, g_, d_ in HITS]   # v3：揺れを強く\nSNAP = [a_ for a_, g_, d_ in HITS if g_ >= 0.02]\nSTOPS = SNAP\n", 1)
    rep('''    tc = twos(t)
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)''', '''    tc = twos(t)
    for a_ in STOPS:
        if a_ <= t < a_ + 0.125: tc = twos(a_)                                             # v3：衝突の瞬間、3コマ止める
    cp, look, lens, shot = CK(t)
    cp = cp + shake(t)
    lens = lens * (1 + max([0.2 * max(0.0, 1 - (t - a_) / 0.25) for a_ in SNAP if t >= a_] + [0.0]))   # v3：スナップズーム''', must=False)
open("create_kb%sv3.py" % n, "w", encoding="utf-8").write(s)
print("wrote create_kb%sv3.py" % n, "snap" if "SNAP" in s else "no-snap", "light" if "0.72, 0.95, 0.93" in s else "no-light")
