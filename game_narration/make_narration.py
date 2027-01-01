"""新作ゲーム宣伝のナレーション（説明役）。AivisSpeech（ローカル）・BGM/効果音なし。各行 約4秒。
使い方: python make_narration.py <style_id> <prefix>"""
import json, sys, urllib.request, urllib.parse, subprocess, os
SID = int(sys.argv[1]); PRE = sys.argv[2]
LINES = [("店員なら、光った色のボタンで反撃！", "てんいんなら、ひかったいろのボタンで、はんげき！"),
         ("妖怪なら、技をつないで最大八連撃！", "ようかいなら、わざをつないで、さいだい、はちれんげき！"),
         ("相手がいなくても、十秒でCPU戦。無料で遊べる！", "あいてがいなくても、じゅうびょうで、シーピーユーせん。むりょうで、あそべる！")]
U = "http://127.0.0.1:10101"
def post(path, data=None, **q):
    r = urllib.request.Request(U + path + "?" + urllib.parse.urlencode(q), data=data, method="POST",
                               headers={"Content-Type": "application/json"})
    return urllib.request.urlopen(r, timeout=300).read()
for i, (txt, yomi) in enumerate(LINES, 1):
    aq = json.loads(post("/audio_query", text=yomi, speaker=SID))
    aq.update(speedScale=[0.95, 1.12, 1.38][i - 1] * float(os.environ.get("SPEEDK", "1.0")), intonationScale=1.25, tempoDynamicsScale=1.1,
              pitchScale=0.0, volumeScale=1.0, prePhonemeLength=0.08, postPhonemeLength=0.12, outputSamplingRate=48000)
    wav = post("/synthesis", json.dumps(aq).encode(), speaker=SID)
    raw = "%s_%d_raw.wav" % (PRE, i); open(raw, "wb").write(wav)
    out = "%s_%d.wav" % (PRE, i)
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", raw, "-af", "loudnorm=I=-16:TP=-1.5:LRA=7", "-ar", "48000", "-ac", "1", "-c:a", "pcm_s16le", out], check=True)
    os.remove(raw)
    d = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", out], capture_output=True, text=True).stdout)
    print(out, round(d, 2), txt)
