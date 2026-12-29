# 毎日1本の自動制作（提案と手順）― 深夜2時のコンビニ

この文書は、毎日1本を「同じ品質・同じ手順で・同じ話を二度作らずに」作るための手順です。
ルールの本体は `kb_production_rules.md` と `.claude/skills/kb-episode/SKILL.md`。ここは、それを毎日まわす段取りだけを書きます。

## 0. しくみ（全体）
1. **定期タスク**（claude.ai の scheduled task・毎日1回・**毎回新しいセッション**）が、このリポジトリの制作ブランチ `claude/blender-block-battle-animation-iv5k32` を開く。
2. 環境 `akiiito` の setup script が、Blender 5.0.1（`/tmp/bvenv`）・AivisSpeech と声・声の仕上げ用 venv を毎回入れる（済み。この文書のために変えていない）。
3. セッションは下の「1日の手順」を順にやり、完成した MP4 と `kb_queue/epNN.json` をコミット・push する。
4. 受け渡し：Google Drive コネクタがつながっていれば、フォルダ「へんな世界。｜動画自動投稿キュー」に MP4 と JSON を保存する。つながっていなければ保存せず、セッションに添付して終わる（認証情報を探さない）。
5. **投稿はしない**（別担当）。公開サイト（henna-sekai/2am-konbini・`docs/`）・公開ブランチは変えない。有料の道具は使わない。

## 1. 二重制作の防ぎ方（`kb_next.py`）
- `python3 kb_next.py status`：最近の5話・次に作る話の番号・前の話の予告（＝今回の客）・当てた人の扱い。
- `python3 kb_next.py check NN`：NN 話がもうあれば終了コード 3。
- `python3 kb_next.py claim`：次の話を予約（`kb_queue/epNN.lock`）。**すぐコミットして push**。push が拒まれたら（同時に別のセッションが予約した）、**作らずに止める**。
- 「ある」とみなすしるし：git の `kb_epNN.mp4`／`kb_eps/epNN.md`／`kb_lines.KBNN`／`kb_queue/epNN.lock`・`.json`。どれか1つでもあれば作らない。
- 1回の実行で作るのは**1本だけ**。前の日の lock が残っていて MP4 がない（途中で止まった）ときは、新しい話に進まず、その話の続きから作る（frames_KBNN が残っていなければ描きなおす）。

## 2. 当てた人・応援してくれた人（作らない）
- `kb_queue/epNN_names.json` を**ユーザーが**書いたときだけ使う。例：
  ```json
  {"winners": "なまえ🍓", "support": ["なまえA"], "source": "2026-12-23 ユーザーがコメントの画像で確認"}
  ```
- ファイルがなければ、当てた人「なし」（「当てた人：なし／次の公開までに当てた人は、動画で紹介します」）・応援の表示なし。
- コメントや BOOTH の名前を、セッションが自分で探したり推測したりしない。

## 3. 1日の手順（定期タスクのセッションがやること）
1. `python3 kb_next.py status` → `claim` → lock をコミット・push（拒まれたら止める）。
2. スキル `kb-episode` の手順どおり：前の話の予告を回収する企画5案 → `kb_eps/epNN.md`（§0〜§11b）→ `python3 kb_check.py NN` の警告をなくす。
   - 型・感情の柱・コメントの仕掛けは、前の話と同じにしない。0〜2秒目に「身近なコンビニの、異常がひとつ」。尺20〜25秒。
   - 声・効果音は既存の素材かオリジナル（AivisSpeech と、スクリプトでの合成）だけ。第三者の曲を再現・追加しない。
3. `kbNN_timing.py`・`kb_lines.KBNN`・`create_kbNN.py`・`make_reel_kbNN.py`（前の話からの写し。**出力ファイル名 kb_epNN.mp4 を必ず直す**）。
4. テスト描画（`--res 0.4 --samples 4 --test …`）→ コンタクトシートで絵を見て直す。
5. 声：`KBNN_WINNERS=… make_reel_kbNN.py --voice`（GAP なし・ずれ shift なしになるまで時刻を直す）。**声を作ってから**本番の描画。
6. 本番：`run_kbNN.sh`（約60〜70分）→ `post_kb6.py --src frames_KBNN --dst frames_KBNN_post` → `make_reel_kbNN.py`。
7. QC：`kb_check.py NN`・ラウドネス（-14 LUFS 付近）・コンタクトシート・1080x1920・尺。§12 に書く（見ていないものは「未確認」）。
8. `captions.md`（投稿文・固定コメント案・レイの返信案3つ）→ `python3 kb_next.py meta NN`（`kb_queue/epNN.json`）。
9. ファイルを1つずつ `git add`（フレームのフォルダは入れない）→ コミット → push。
10. Drive コネクタがあれば、MP4 と `kb_queue/epNN.json` をキューのフォルダに保存。なければ添付して、つなぎ方を書く。
11. ディスクが足りないときは、**いちばん古い**フレームのフォルダから消す（今の話と、最後に送った話のフレームは残す）。消したら報告する。

## 4. 定期タスクの設定案（まだ作っていない）
- 種類：毎回新しいセッション（create_new_session_on_fire）・環境 `akiiito`・リポジトリ akiiito/akiiito。
- 時刻案：毎日 13:47（日本時間）。描画に約1時間かかるので、別担当の投稿時刻の2時間以上前。
- 通知：終わったらスマホに通知（push）。メールはユーザーが望んだときだけ。
- プロンプト案：
  > 『深夜2時のコンビニ』の次の1話を作る。ブランチ claude/blender-block-battle-animation-iv5k32 で、kb_auto_daily.md の「1日の手順」を順に守る。最初に `python3 kb_next.py claim` → lock をコミット・push。終了コード3か push が拒まれたら、何も作らずに終わる。当てた人・応援は kb_queue/epNN_names.json があるときだけ（なければ「なし」・空）。投稿・公開はしない。公開サイト・henna-sekai/2am-konbini・docs/ は変えない。有料の道具は使わない。完成した MP4 と kb_queue/epNN.json をコミット・push し、Google Drive コネクタがあれば「へんな世界。｜動画自動投稿キュー」に保存、なければ添付する。QC で確認できなかったことは「未確認」と書く。

## 5. Google Drive への保存（受け渡し）
- 今のところ、このセッションには Google Drive コネクタがつながっていない（コネクタ一覧に Drive がない）。
- つなぎ方：https://claude.ai/customize/connectors で「Google Drive」を追加し、Google アカウントでログインして許可する。つないだあとに始めたセッション（定期タスクも）で使える。
- つないだあとの保存先：フォルダ「へんな世界。｜動画自動投稿キュー」（https://drive.google.com/drive/folders/17V8z5EyK35nLBuUxQRdlG6-qf2IDIuyC）。ファイル名は `kb_epNN.mp4` と `kb_epNN.json`（中身は `kb_queue/epNN.json`）。
- 保存の前に、そのフォルダがだれに見えるか確かめる（外に公開されているフォルダには置かない）。

## 6. 自動にしないもの（人が決める）
- 当てた人・応援してくれた人の名前（ユーザーが確認して `epNN_names.json` に書く）。
- 投稿（別担当）。
- 視聴の数字（24h・7d）。ユーザーに聞く。作らない。
