import subprocess, sys
from PIL import Image
P = {  # キャラ: (話, 秒, 切り抜きの上端y)
 "rei": (28, 7.3, 380), "shin": (30, 13.3, 300), "baba": (21, 2.1, 330), "toumei": (22, 25.3, 250),
 "yurei": (23, 13.3, 300), "kappa": (25, 3.3, 520), "nura": (26, 8.3, 300), "ittan": (27, 15.3, 300),
 "kasa": (28, 4.3, 520), "nuri": (29, 23.3, 80), "vamp": (30, 6.3, 520), "zashi": (31, 20.8, 540),
 "tanu": (32, 14.3, 480), "neko": (33, 0.3, 330), "kyon": (34, 5.3, 470), "wolf": (35, 5.8, 520)}
only = sys.argv[1:] or list(P)
for k in only:
    e, t, y = P[k]
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-ss", str(t), "-i", f"/home/user/akiiito/kb_ep{e}.mp4", "-frames:v", "1", f"raw_{k}.png"], check=True)
    im = Image.open(f"raw_{k}.png").convert("RGB").crop((60, y, 1020, y + 960)).resize((360, 360), Image.LANCZOS)
    im.save(f"/home/user/akiiito/game/kb_night/chara/{k}.jpg", quality=86)
W = Image.new("RGB", (360 * 8, 360 * 2))
for i, k in enumerate(P): W.paste(Image.open(f"/home/user/akiiito/game/kb_night/chara/{k}.jpg"), ((i % 8) * 360, (i // 8) * 360))
W.resize((1800, 450)).save("chara_sheet.jpg")
