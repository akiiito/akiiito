"""
yt/ep_voice.py ― 長編の台詞を AivisSpeech Engine（127.0.0.1:10101）で1行ずつ作る。話の番号は環境変数 EP（既定 1）
  EP=N python3 yt/ep_voice.py [--only 12,13] [--force]
  → yt/voice_epN/NNN.wav（48kHz モノラル）と yt/voice_epN/index.json（長さ・同じ声スコア）。声の割り当ては epN_script.py の META["cast"]
  声は make_reel.py の作り方（候補の読み・録り直し・話者照合で「同じ人の声か」を測る）をそのまま使う。
  クレジット（ACML 1.0）：まお / M1 / M2 / 阿井田 茂（概要欄に書く）
"""
import os, sys, re, json, wave
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); sys.path.insert(0, HERE)
os.environ.setdefault("SPK_MODEL", "/tmp/claude-0/s/840844851873/scratchpad/spk/voxceleb_resnet34_LM.onnx")
import make_reel as R
import importlib
EPN = os.environ.get("EP", "1")
SCRIPT = importlib.import_module("ep%s_script" % EPN)
PANELS = SCRIPT.PANELS

SR = R.SR
OUT = os.path.join(HERE, "voice_ep%s" % EPN); os.makedirs(OUT, exist_ok=True)
R.VV_CAST.update(SCRIPT.META["cast"])
R.VOICE.update(SCRIPT.META["voice_fx"])
R.SPK_REF_TEXT[:] = ["いらっしゃいませ", "温めますか", "レシートはご利用ですか", "またお越しくださいませ", "袋はご入用ですか"]
READ = list(SCRIPT.META.get("read", [])) + [("長編、第1話", "ちょうへん、だいいちわ"), ("長編、第2話", "ちょうへん、だいにわ"), ("深夜２時", "しんやにじ"), ("其の一", "そのいち"), ("其の零", "そのゼロ"), ("10円玉", "じゅうえんだま"), ("15枚", "じゅうごまい"), ("150円", "ひゃくごじゅうえん"),
        ("10円", "じゅうえん"), ("２時", "にじ"), ("３日目", "みっかめ"), ("３日間", "みっかかん"), ("４回", "よんかい"), ("K.O.", "ケーオー"),
        ("星１つ", "ほしひとつ"), ("最後の１つ", "さいごのひとつ"), ("１つ", "ひとつ"), ("０円", "ゼロえん"), ("異形", "いぎょう"), ("最後尾", "さいこうび"),
        ("小僧", "こぞう"), ("貧乏神", "びんぼうがみ"), ("呪い", "のろい"), ("呪われ", "のろわれ"), ("土下座", "どげざ"), ("口コミ", "くちコミ"),
        ("不在", "ふざい"), ("当店", "とうてん"), ("業務", "ぎょうむ"), ("お預かり", "おあずかり"), ("俺", "おれ"), ("来ますよ", "きますよ"),
        ("来ますかね", "きますかね"), ("来たら", "きたら"), ("来ない", "こない"), ("来るんだ", "くるんだ"), ("来て", "きて"), ("お通り", "おとおり"),
        ("いつも通り", "いつもどおり"), ("金を", "かねを"), ("腹", "はら"), ("方です", "かたです"), ("方は", "かたは"), ("見えない方", "みえないかた"),
        ("自称", "じしょう"), ("何が", "なにが"), ("一番", "いちばん"), ("帰って", "かえって"), ("今日", "きょう"), ("２時の", "にじの"),
        ("２時ちょうど", "にじちょうど"), ("取りついて", "とりついて"), ("包み", "つつみ"), ("名のる", "なのる")]

def src_text(line):
    s = line["sub"].replace("\n", "")
    s = re.sub(r"[（）「」『』“”]", "", s).replace("――", "、").replace("…", "、").replace("！？", "？").strip("、 ")
    s = re.sub(r"、+([！？!?])", r"\1", s); s = re.sub(r"、+", "、", s)
    for a, b in READ: s = s.replace(a, b)
    return s or line["say"]

def lines():
    out = []
    for pi, p in enumerate(PANELS):
        for li, l in enumerate(p["lines"]):
            out.append((pi, li, l))
    return out

def synth(who, text, style):
    sid, sid_sh, pitch, spd, inton = R.VV_CAST[who]
    loud = style == "shout"
    if loud: inton += 0.4; sid = sid_sh
    if style == "small": inton -= 0.2; spd *= 0.92
    check = os.path.exists(R.SPK_MODEL)
    ref = R.spk_ref(who) if check else None
    cands = [text, re.sub(r"[！!]+", "", text)]
    best = None
    for c in dict.fromkeys(x for x in cands if x):
        for _take in range(6 if check else 1):
            x, sr, kana = R.vv_synth(c, sid, pitch, spd, inton)
            x = R.trim_voice(x, sr)
            sim = float(R.spk_emb(x, sr) @ ref) if check else 0.0
            if best is None or sim > best[0]: best = (sim, x, sr, kana, c)
            if sim >= 0.62: break
        if best[0] >= 0.62: break
    sim, x, sr, kana, c = best
    if sr != SR: x = R.resample(x, int(len(x) * SR / sr))
    x = R.hp(x, 80)
    x = x * (0.17 / max(np.sqrt(np.mean(x ** 2)), 1e-4))
    x = np.tanh(x * 1.15) / 1.15
    dry = len(x) / SR
    x = R.reverb(R.fade(x, 0.004, 0.12), R.VOICE.get(who, (0, 0, 0, 0))[3] * 0.4)
    gain = R.VOICE.get(who, (0, 0, 1.2, 0))[2] * (1.25 if loud else 1.1) * (0.8 if style == "small" else 1.0)
    return x * gain, dry, sim, kana, c

def main():
    only = [int(v) for v in sys.argv[sys.argv.index("--only") + 1].split(",")] if "--only" in sys.argv else None
    idx_path = os.path.join(OUT, "index.json")
    old = json.load(open(idx_path)) if os.path.exists(idx_path) else {}
    cache = {}                                                     # 台詞を足しても作り直さないよう、(話し手, 文) で使いまわす
    for kk, v in old.items():
        wp = os.path.join(OUT, kk + ".wav")
        if v.get("text") and os.path.exists(wp): cache[(v["who"], v["text"])] = (open(wp, "rb").read(), v)
    idx = {}
    for k, (pi, li, l) in enumerate(lines()):
        key = "%03d" % k
        if not l["say"]:
            idx[key] = dict(panel=pi, line=li, who=l["who"], dur=0.0, sim=None, text=""); continue
        text = src_text(l)
        wav = os.path.join(OUT, key + ".wav")
        if only is not None and k not in only:
            if key in old: idx[key] = old[key]
            continue
        if only is None and "--force" not in sys.argv and (l["who"], text) in cache:
            data, v = cache[(l["who"], text)]; open(wav, "wb").write(data); idx[key] = dict(v, panel=pi, line=li); continue
        x, dry, sim, kana, c = synth(l["who"], text, l["style"])
        with wave.open(wav, "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR)
            w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
        idx[key] = dict(panel=pi, line=li, who=l["who"], dur=round(dry, 3), sim=round(sim, 3), text=text, used=c, kana=kana)
        print("voice %s %-5s %5.2fs same-voice %.2f  %s  [%s]" % (key, l["who"], dry, sim, c, kana), flush=True)
        json.dump(idx, open(idx_path, "w"), ensure_ascii=False, indent=1)
    json.dump(idx, open(idx_path, "w"), ensure_ascii=False, indent=1)
    sims = {}
    for v in idx.values():
        if v.get("sim") is not None: sims.setdefault(v["who"], []).append(v["sim"])
    for who, v in sorted(sims.items()):
        print("VOICE CHECK %-5s lines %3d  mean %.2f  min %.2f" % (who, len(v), np.mean(v), min(v)))
    print("total speech %.1fs" % sum(v["dur"] for v in idx.values()))

if __name__ == "__main__":
    main()
