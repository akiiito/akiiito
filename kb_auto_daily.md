# 毎日の制作（運用と手順）― 深夜2時のコンビニ（2026-12-30 改訂：二段階運用）

ルールの本体は `kb_production_rules.md` と `.claude/skills/kb-episode/SKILL.md`。ここは、それを毎日まわす段取りだけを書く。

## 0. 運用方針（2026-12-30 09:27 ドミール経由のユーザー指示）
- **1日最大3本**。公開目標 **JST 06:00・12:00・16:00**。間に合わない枠は見送ってよい（品質を落とさない）。
- **担当**：ドミール＝各媒体（Instagram・YouTube・TikTok）の公式コメントの確認・正解者と BOOTH 支援者の確認・画像とキャプション・**投稿**・公開確認。
  Claude＝動画の制作・QC・メタデータ。**Claude は投稿しない**。公開サイト（henna-sekai/2am-konbini・`docs/`）・課金設定は変えない。有料の道具・別アカウント・Claude の定期タスクは使わない／作らない。
- **二段階**：
  1. **本体（hold）**：前の話の本体の描画が終わったら、コメントを待たずに次の話の本体を作る。当てた人は「確認中」、画面全体に透かし「仮版・公開不可」。**公開不可**。
  2. **確定（finalize）**：ドミールが各枠の公開前に確認ずみのデータを渡したら、描いた絵を使いなおして名前・字幕・声だけ差し替え、QC して**媒体別の公開できる版を別ファイル**で出す（数分）。
- **未確認は「なし」ではない**。未確認の媒体（いまは TikTok）の確定版は作らない。TikTok が再開して確認できたら、その時に TikTok 版を作る。
- 既存の保管版・描画ずみの絵・公開ずみの第37話は**消さない・上書きしない**（確定版は別名）。
- 公開の記録：第37話は Instagram（https://www.instagram.com/reel/DhifGGLgbng/）と YouTube Shorts（https://youtube.com/shorts/Qqvl_dq9ET8）で公開ずみ。TikTok は未確認・未投稿（`kb_queue/ep37.json`）。

## 1. ファイル（受け渡し）
| 物 | ファイル | 公開 |
|---|---|---|
| 本体の保管版 | `kb_epNN_hold.mp4` ＋ `kb_queue/epNN_hold.json`（第38話は、先に作った `kb_ep38.mp4` も保管版：仮に「なし」と出ている・公開不可） | **不可** |
| 媒体別の確定版 | `kb_epNN_final_instagram.mp4`／`_youtube.mp4`／`_tiktok.mp4` ＋ `kb_queue/epNN_final_<媒体>.json`（`publishable: true` のものだけ公開できる） | 可（投稿はドミール） |
| 確認用の画像 | `kb_queue/epNN_<版>_check.png`（冒頭・名前のカード・注・最後の予告） | ― |
| 作品メタデータ | `kb_queue/epNN.json`（タイトル・第何話・あらすじ・前の予告の答え・次回予告・出力ファイル名・SHA-256・尺・ラウドネス） | ― |
| 投稿文 | `captions.md`（投稿文・固定コメント案・レイの返信案3つ） | ― |
| 進み具合 | `kb_queue/progress.jsonl`（日本時間の開始・終了。`python3 kb_next.py progress`） | ― |
| ドミールからの入力 | `kb_queue/epNN_input.json`（形は `kb_queue/INPUT_TEMPLATE.json`） | ― |
- Google Drive コネクタは未接続 → 成果物はこのセッションに添付する（つながったら「へんな世界。｜動画自動投稿キュー」に保存。外に公開されたフォルダには置かない）。
- すべて制作ブランチ `claude/blender-block-battle-animation-iv5k32` にコミット・push（フレームのフォルダは入れない）。

## 2. ドミールの入力（`kb_queue/epNN_input.json`）
- 媒体ごとに `status`（`confirmed`／`unconfirmed`）と、`confirmed` なら `winners`（表示名どおり・絵文字もそのまま。いなければ `[]`）。`post_url`・`evidence`（どのコメントか）があるとよい。
- `supporters`（BOOTH で掲載を希望した名前）と `supporters_confirmed: true`。`checked_by`・`checked_at`。
- `winners_display`：`all_confirmed`（既定：確認ずみの全媒体の正解者を出す）／`platform`（その媒体の正解者だけ）。
- 未確認の媒体があるときは、名前の下に「おめでとうございます（Instagram・YouTube）」のように、確認した媒体を小さく出す。正解者がいないと確認できた時だけ「当てた人（Instagram・YouTube）：なし」。
- `requests`・`trends` は次の話の企画5案に入れて比べる（採用した話には「リクエストより」と出す）。
- コメントや BOOTH の名前を、Claude が自分で探したり推測したりしない。

## 3. コマンド
```
python3 kb_next.py status                 # 最近の話・次に作る話・前の話の予告
python3 kb_next.py claim                  # 次の話を予約（kb_queue/epNN.lock）→ すぐコミット・push。拒まれたら作らない（二重制作の防止）
python3 kb_next.py log NN 工程 start|end メモ   # 進み具合
python3 kb_next.py ready NN               # 確定版に進めるか（0＝進める／4＝入力が足りない → 保管版のまま）
python3 kb_finalize.py NN --hold          # 保管版 kb_epNN_hold.mp4（当てた人：確認中・透かし）
python3 kb_finalize.py NN --platform instagram   # 確定版（未確認の媒体は終了コード 4 で止まる。QC に問題があれば 5）
python3 kb_finalize.py NN --platform youtube     # 中身が同じなら作りなおさずに写す（数秒）
python3 kb_finalize_patch.py NN           # 新しい make_reel_kbNN.py に hold／final の切りかえを入れる（前の話から写した時は入っている）
```
怪異の重複の防止（2026-12-30 追加：第39話で予告の塗り壁が第29話で登場ずみだと見落とした）：企画の前に、`kb_eps/*.md` の1行目（題名と怪異）を全部ならべて照合する。登場ずみの怪異を予告に出すときは「再来店」として、前の話と別の解決にする。
二重制作の防止：git の `kb_epNN.mp4`／`kb_epNN_hold.mp4`／`kb_eps/epNN.md`／`kb_lines.KBNN`／`kb_queue/epNN.lock`・`.json` のどれかがあれば、その話は作らない。

改善方針（2026-12-30 14:37 本人承認・第42話から）：`kb_production_rules.md` §21 を企画の前に読む。要点 ① 0〜1秒は事件、2〜3秒までに問題を大きく短い字幕で／正解者カードはオチの直後（`CARD_LATE`）② 3本に1本は実験回・第41〜45話の仮説を §21 の表に ③ 軽い描画のまま光・奥行き・アップ・切り返し・緩急 ④ 字幕は1カット1メッセージ、会話・説明・バトルUIを重ねない ⑤ ゲーム告知は参加型。

ゲーム告知パーツ（2026-12-30 14:00 ドミール経由のユーザー指示）：**4〜5話に1回**、本編のあとに実在のブラウザゲーム『深夜2時の夜勤』（https://henna-sekai.github.io/2am-konbini/）の告知を、**本編とは別のMP4（5〜10秒）**で作る。
- 素材は実物だけ：公開版を `node game/record_game_promo.js <フォルダ>` で1コマずつ撮る → `python3 make_kb_game_promo.py kb_epNN_game.mp4 --frames=<フォルダ>`。音はゲーム本体の `2am-konbini/snd`（bgm・レイの声・効果音）。
- **参加型**（本人方針⑤）：異変の映る場面で「あなたなら、この異変に気づく？」と問い、少し待ってから答え（実際のゲームの「異常あり」→ 結果）を見せる。
- 文字は実在する機能だけ（インストール不要・ブラウザで遊べる・5晩モード／無限モード（ランキング）・結果をキャラでたとえる）。ない機能・数字・感想を書かない。
- 音は、ユーザーの既存のオリジナル・許諾ずみの素材だけ（ゲーム本体の `snd`）。外部の曲を取ってきたり、作り直したりしない。
- 本編の中身（前回の当てた人・予告・レシート・HOLD）は変えない。告知は別ファイルなので、当てた人の差し替え（確定版）にも影響しない。
- 記録：`kb_queue/epNN.json` の `game_promo`（ファイル・sha256・尺・素材の撮影時刻）。前回の告知：第41話（2026-12-30）→ 次は第45〜46話。

## 4. 1本の手順と時間の目安（実測）
| 工程 | 時間 | メモ |
|---|---|---|
| 予約・企画5案・制作シート・kb_check | 15〜20分 | `claim` → lock を push。前の話の予告を回収。型・柱・コメントの仕掛けは前の話と別 |
| 素材・場面のスクリプト（前の話から写す）・テスト描画と直し | 20〜30分 | テスト描画は1回約2分（`--res 0.4 --samples 4 --test …`） |
| 声（`KBNN_WINNERS=未確認 KBNN_OUT=hold make_reel_kbNN.py --voice`） | 3〜5分 | GAP なし・ずれなしまで。**声を作ってから本描画** |
| 本描画（`run_kbNN.sh`・607コマ） | 60〜75分 | 1コマ約11〜14秒（ほかの作業と重なると遅くなる） |
| 仕上げ（`post_kb6.py`） | 約8分 | |
| 保管版（`kb_finalize.py NN --hold`）・QC・コンタクトシート・§12・captions・`meta` | 10〜15分 | |
| **本体の合計** | **約2〜2.5時間** | |
| 確定版（ドミールの入力のあと） | 正解者あり約4分／なし約2分／同じ中身の2つ目の媒体は数秒 | 声の作りなおし（止め1.6秒「…よく、見てますね」）を含む |
- 1日3枠に合わせる時：前の話の本描画が終わった時点で次の話の企画を始める（描画は1本ずつ。2本同時に描くと両方遅くなる）。
- ディスクが足りないときは、**いちばん古い**フレームのフォルダから消す（今の話と、最後に送った話のフレームは残す。確定版を作るまでは、その話の `frames_KBNN_post` も残す）。消したら報告する。

## 5. 起動の仕方
- Claude の中の定期タスクは作らない。ドミールの定期チェックから、この制作セッションに依頼する。例：
  > 第38話の確定版を作ってください。入力：{… INPUT_TEMPLATE.json の形 …}。投稿はしない。
- 依頼が来たら：入力を `kb_queue/epNN_input.json` に保存 → `kb_next.py ready NN` → `kb_finalize.py NN --platform …`（確認ずみの媒体ぶん）→ 確認画像を見る → コミット・push → 添付。
- 依頼がなくても、前の話の本体が終わっていれば次の話の本体（hold）を進める（予約の lock がある話は作らない）。

## 6. 人が決めるもの
- 当てた人・応援してくれた人の名前・要望（ドミールが確認して `epNN_input.json`）。
- 公開するかどうか・公開の順番・投稿（ドミール／ユーザー）。
- 視聴の数字（24h・7d）。聞く。作らない。
