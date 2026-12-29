# 毎日1本の制作（運用と手順）― 深夜2時のコンビニ

この文書は、毎日1本を「同じ品質・同じ手順で・同じ話を二度作らずに」作るための手順です。
ルールの本体は `kb_production_rules.md` と `.claude/skills/kb-episode/SKILL.md`。ここは、それを毎日まわす段取りだけを書きます。

## 0. しくみ（全体）― 2026-12-22 ユーザー指示の運用方針
1. **公開の順番**：最初に公開するのは、完成ずみの**第37話**（フランケン・当てた人 licht0708poteto 入り）。第38話は完成しても**公開せず保管**（`kb_queue/ep38.json` の status は `hold`）。
2. **制作の始まり方**：別担当**ドミール**が Instagram・YouTube・TikTok の全コメントと BOOTH の支援を確認し、
   正解者名・BOOTH 支援者・取り入れたい要望／トレンドを `kb_queue/epNN_input.json`（形は `kb_queue/INPUT_TEMPLATE.json`）にして、
   **この制作セッション**に「第NN話を作って」と依頼する。その依頼が来たときだけ次の話を作る。
3. **Claude の中だけで動く毎日の定期タスクは、まだ作らない・有効にしない**（ドミールの定期チェックから、同じ制作セッションを起動する方式を優先）。
4. **データがないのは「なし」ではない**。入力がそろうまで（`python3 kb_next.py ready` が 0 を返すまで）新作を始めない。名前を作らない・推測しない。
5. 受け渡し：Google Drive コネクタは未接続 → 成果物（MP4・メタデータ JSON）はこのセッションに添付する。
6. **投稿はしない**（別担当）。公開サイト（henna-sekai/2am-konbini・`docs/`）・公開ブランチ・課金設定は変えない。有料の道具は使わない。
7. 制作はこれまでと同じブランチ `claude/blender-block-battle-animation-iv5k32`、同じパイプライン（下の「1本の手順」）。環境 `akiiito` の setup script が Blender・AivisSpeech と声・声の仕上げ用 venv を入れる（変えていない）。

## 1. 二重制作の防ぎ方（`kb_next.py`）
- `python3 kb_next.py status`：最近の5話・次に作る話の番号・前の話の予告（＝今回の客）・当てた人の扱い。
- `python3 kb_next.py check NN`：NN 話がもうあれば終了コード 3。
- `python3 kb_next.py ready`：次の話の入力（ドミールの確認）がそろっているか。そろっていなければ終了コード 4 → **作らずに、足りないものをドミールに返す**。
- `python3 kb_next.py claim`：入力がそろっていて、まだない話だけを予約（`kb_queue/epNN.lock`）。**すぐコミットして push**。push が拒まれたら（同時に別のセッションが予約した）、**作らずに止める**。
- 「ある」とみなすしるし：git の `kb_epNN.mp4`／`kb_eps/epNN.md`／`kb_lines.KBNN`／`kb_queue/epNN.lock`・`.json`。どれか1つでもあれば作らない。
- 1回の実行で作るのは**1本だけ**。前の日の lock が残っていて MP4 がない（途中で止まった）ときは、新しい話に進まず、その話の続きから作る（frames_KBNN が残っていなければ描きなおす）。

## 2. 当てた人・応援してくれた人・要望（作らない）
- `kb_queue/epNN_input.json`（ドミールが確認して渡したもの）だけを使う。必須：`checked_by`・`checked_at`・`platforms_checked`（instagram・youtube・tiktok の3つ）・`winners`・`winners_confirmed: true`・`supporters`・`supporters_confirmed: true`。
- `winners: []` かつ `winners_confirmed: true` のときだけ、動画に「当てた人：なし／次の公開までに当てた人は、動画で紹介します」と出す。
- 名前は表示名どおり（絵文字もそのまま）。`KBNN_WINNERS`（「／」区切り）・`KBNN_SUPPORT` に入れて組み立てる。当てた人がいれば、レイ「…よく、見てますね」の止め（1.6秒）が入るので `--voice` を作りなおす。
- `requests`・`trends` は企画5案に入れて比べる（採用した話には「リクエストより」と出す。rules §19 C4）。
- コメントや BOOTH の名前を、セッションが自分で探したり推測したりしない。

## 3. 1本の手順（ドミールから依頼が来たとき、この制作セッションがやること）
1. `python3 kb_next.py status` → `ready`（4 なら止めて、足りないものを返す）→ `claim` → lock をコミット・push（拒まれたら止める）。
2. スキル `kb-episode` の手順どおり：前の話の予告を回収する企画5案 → `kb_eps/epNN.md`（§0〜§11b）→ `python3 kb_check.py NN` の警告をなくす。
   - 型・感情の柱・コメントの仕掛けは、前の話と同じにしない。0〜2秒目に「身近なコンビニの、異常がひとつ」。尺20〜25秒。
   - 声・効果音は既存の素材かオリジナル（AivisSpeech と、スクリプトでの合成）だけ。第三者の曲を再現・追加しない。
3. `kbNN_timing.py`・`kb_lines.KBNN`・`create_kbNN.py`・`make_reel_kbNN.py`（前の話からの写し。**出力ファイル名 kb_epNN.mp4 を必ず直す**）。
4. テスト描画（`--res 0.4 --samples 4 --test …`）→ コンタクトシートで絵を見て直す。
5. 声：`KBNN_WINNERS=… make_reel_kbNN.py --voice`（GAP なし・ずれ shift なしになるまで時刻を直す）。**声を作ってから**本番の描画。
6. 本番：`run_kbNN.sh`（約60〜70分）→ `post_kb6.py --src frames_KBNN --dst frames_KBNN_post` → `make_reel_kbNN.py`。
7. QC：`kb_check.py NN`・ラウドネス（-14 LUFS 付近）・コンタクトシート・1080x1920・尺。§12 に書く（見ていないものは「未確認」）。
8. `captions.md`（投稿文・固定コメント案・レイの返信案3つ）→ `python3 kb_next.py meta NN --status hold`（`kb_queue/epNN.json`）。公開してよいかはユーザーが決める（決まったら `--status ready_to_publish`）。
9. ファイルを1つずつ `git add`（フレームのフォルダは入れない）→ コミット → push。
10. MP4 と `kb_queue/epNN.json` をこのセッションに添付する（Drive コネクタは未接続。つながったら §5 のフォルダに保存）。
11. ディスクが足りないときは、**いちばん古い**フレームのフォルダから消す（今の話と、最後に送った話のフレームは残す）。消したら報告する。

## 4. 起動の仕方（ドミールの定期チェックから）
- Claude の中の毎日の定期タスクは**作らない・有効にしない**（2026-12-22 ユーザー指示）。
- ドミールがコメントを確認したら、`kb_queue/epNN_input.json` の中身を添えて、この制作セッションに依頼する。依頼文の例：
  > 第39話を作ってください。入力（kb_queue/ep39_input.json）：{…INPUT_TEMPLATE.json の形…}。投稿・公開はしない。
- セッションは入力をファイルに保存してコミットし、`kb_next.py ready` → `claim` から始める。1回の依頼で作るのは1本だけ。
- 将来、Claude の中で定期タスクにするときも、最初に `kb_next.py ready` が 0 でなければ何も作らずに終わる、という同じ入口にする（その時はユーザーに確認してから作る）。

## 5. Google Drive への保存（受け渡し）
- 今のところ、このセッションには Google Drive コネクタがつながっていない（コネクタ一覧に Drive がない）→ 成果物はこのセッションに添付（ユーザー了承 2026-12-22）。
- つなぎ方：https://claude.ai/customize/connectors で「Google Drive」を追加し、Google アカウントでログインして許可する。つないだあとに始めたセッション（定期タスクも）で使える。
- つないだあとの保存先：フォルダ「へんな世界。｜動画自動投稿キュー」（https://drive.google.com/drive/folders/17V8z5EyK35nLBuUxQRdlG6-qf2IDIuyC）。ファイル名は `kb_epNN.mp4` と `kb_epNN.json`（中身は `kb_queue/epNN.json`）。
- 保存の前に、そのフォルダがだれに見えるか確かめる（外に公開されているフォルダには置かない）。

## 6. 自動にしないもの（人が決める）
- 当てた人・応援してくれた人の名前・要望（ドミールが確認して `epNN_input.json` に書く）。
- 公開するかどうか・公開の順番（ユーザー。最初は第37話。第38話は保管）。
- 投稿（別担当）。
- 視聴の数字（24h・7d）。ユーザーに聞く。作らない。
