"""
make_kb12_assets.py ― 第12話 来店編「鬼は、外」（四天王・鬼）
  鬼の顔（黄色い瞳・男の子の顔のつくり：肌の色は頭の材質で赤くする）
"""
import os
import s3_face as F
HERE = os.path.dirname(os.path.abspath(__file__)); A = os.path.join(HERE, "s3_assets")
for e in F.COMBO: F.face(os.path.join(A, "face_oni_%s.png" % e), ((150, 90, 0), (255, 215, 40)), e, girl=False)
