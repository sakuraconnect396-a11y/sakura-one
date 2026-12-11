# 練習メニューのブラウザテスト

Python 3.9以上とPlaywright for Pythonを使用します。

```sh
python -m pip install playwright
python -m playwright install chromium
python tests/training_planner_browser.py
```

インストール済みのChromiumを使う場合は、環境変数 `SAKURA_TEST_CHROMIUM` に実行ファイルのパスを指定します。テスト時にアプリはローカルHTTPサーバーで開き、Supabaseには架空の応答を返します。月間・週間・カレンダー、月移動、種別、貼り付け、コピー、競合時の未送信入力、ログアウト、オフライン起動を確認します。

実際のSupabaseアクセス権限は [配信のアクセス検証](https://github.com/sakuraconnect396-a11y/sakura-one/pull/5) で別途確認します。
