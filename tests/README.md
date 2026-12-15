# Ver.1.0 の一括ローカル再検証

Docker・Supabase本番・有料サービスを使わずに、Ver.1.0の安全性・統合・復元の検査をまとめて実行します。

```sh
bash tests/verify_v1_local.sh            # 単体・競合・ブラウザ（数分）
bash tests/verify_v1_local.sh --recovery # 0.35→0.52の移行・復元まで（10分以上）
```

前提は PostgreSQL 16 以上の `initdb`/`pg_ctl`/`psql`/`pg_dump`/`pg_restore`（PATH上、または `/usr/lib/postgresql/<版>/bin`）、Python 3.10以上と psycopg 3、Node.js 22以上です。ブラウザ検査には `npm ci --prefix tests/reflection-052 --ignore-scripts` と `tests/reflection-052/node_modules/.bin/playwright install --with-deps chromium webkit` が必要です。クラスタは実行ごとに使い捨てで、本番や実データには接続しません。実機・本番環境の確認は別途必要です。

`tests/run_release_recovery_040.sh` は Docker がなければローカルPostgreSQLで動きます。明示する場合は `SAKURA_RECOVERY_BACKEND=local bash tests/run_release_recovery_040.sh catalog` を実行します（`synthetic` は架空スキーマ、`catalog` は旧版カタログの複製と8区分の定義照合）。

# 練習メニューのブラウザテスト

Python 3.9以上とPlaywright for Pythonを使用します。

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/training_planner_browser.py
```

インストール済みのChromiumを使う場合は、環境変数 `SAKURA_TEST_CHROMIUM` に実行ファイルのパスを指定します。テスト時にアプリはローカルHTTPサーバーで開き、Supabaseには架空の応答を返します。月間・週間・カレンダー、月移動、種別、貼り付け、コピー、競合時の未送信入力、ログアウト、オフライン起動を確認します。

実際のSupabaseアクセス権限は [配信のアクセス検証](https://github.com/sakuraconnect396-a11y/sakura-one/pull/5) で別途確認します。

## 0.35の日誌権限テスト（無料・ローカル）

Dockerで `bash tests/run_diary_local_auth.sh` を実行します。外部ネットワークへ接続しない一時DB、Supabase Auth、PostgRESTで、架空の6アカウントを使います。Authが実際に発行したトークンで、コーチ・選手・紐づく保護者・別チーム・紐づかない保護者・所属解除済みの閲覧範囲と、日誌編集の拒否・成功を確認します。匿名と不正署名も拒否されることを確認します。Supabaseの新規プロジェクト、外部メール、本番接続は不要です。

画面から実Authと日誌APIをつなぐ場合は `SAKURA_TEST_AUTH_BROWSER=1 bash tests/run_diary_local_auth.sh` を使います。PlaywrightとChromiumが必要です。認証・所属・選手・日誌・日誌集計は隔離した本物のAuthとPostgRESTへ転送し、お知らせや出欠など対象外の読取は架空の空応答を使います。実環境へのネットワーク通信は遮断します。
