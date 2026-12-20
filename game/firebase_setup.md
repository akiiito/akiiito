# ランキング（Googleログイン）の準備：Firebase

ゲーム本体：https://henna-sekai.github.io/2am-konbini/ （GitHub Pages。リポジトリ henna-sekai/2am-konbini。元のファイルはこのリポジトリの `docs/`）

ランキングと「開発者へのコメント」は Firebase（Google の無料サービス）に保存する。
見るのはだれでも、登録したい人だけ Google でログイン。のせるのはニックネーム・晩数・キャラ名だけ。

## 1回だけやること（ユーザーが行う。約10分・無料の Spark プラン）
1. https://console.firebase.google.com/ を開き、「プロジェクトを作成」。名前は例：`shinya2ji-yakin`。Google アナリティクスは「オフ」でよい。
2. 左のメニュー「構築 → Authentication」→「始める」→「ログイン方法」で **Google** を有効にする（サポートメールは自分のもの）。
3. Authentication →「設定」→「承認済みドメイン」に **`henna-sekai.github.io`** を追加。
4. 「構築 → Firestore Database」→「データベースを作成」→ 場所は `asia-northeast1（東京）`、**本番環境モード**で開始。
5. Firestore →「ルール」に `game/firestore.rules` の中身を貼って「公開」。
6. プロジェクトの設定（歯車）→「マイアプリ」→ ウェブ（`</>`）でアプリを追加（Hosting はチェック不要）。
   表示される `const firebaseConfig = { apiKey: ..., authDomain: ..., projectId: ..., ... }` を Claude に渡す。
   （この値は公開してよいもの。守りは手順5のルールで行う）

## Claude がやること
- `docs/index.html` の `const FIREBASE = null;` を、渡された設定に書きかえて公開する。

## 届いたコメントの読み方
- Firebase コンソール →「Firestore Database」→「データ」→ `feedback` を開くと、1件ずつ見られる（text が本文、name が名前、night・mode は送ったときの夜と遊び方）。
- コメントはゲームを遊ぶ人からは見えない。送るのにログインは不要。同じ端末からは1分に1回まで。
- 読んだあと消したいときは、その行の「︙」→ 削除。

## 注意
- YouTube・Instagram・LINE などのアプリ内ブラウザでは、Google ログインが止められることがある。
  その場合は画面に「ブラウザで開く」を案内する。遊ぶこと自体はアプリ内でもできる。
- 晩数は端末から送られる値なので、ズルを完全には防げない（上限 999 晩までに制限）。おかしな記録は Firestore の画面から消せる。
