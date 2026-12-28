# β178 ホーム画面起動・通信障害の追加検証

2026-12-25 14:15 JST開始。公開β178に接続して確認したのは未認証の公開静的資産のみ。HTMLはCloudflare挿入スクリプト除去後SHA256 `ed510b23393b99b27afd6dd70b19903a836d6ed7eaa133ac3f12aa2b70f8dad5`、公開source `b39fac4eb5a716ee644406727142d560b1e37034` のβ178と同じ。実アカウント、個人情報、実DBを使用しない。

- 公開 `sw.js`: SHA256 `47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579`、200 `text/javascript`、`Cache-Control: public, max-age=0, must-revalidate`。index/manifest/Apple iconも同じ再検証キャッシュ指示、200。`offline.html` は307→200だがworker内蔵のoffline HTMLなのでredirectに依存しない。
- `manifest.webmanifest`: 200 `application/manifest+json`、`id/start_url/scope=./`、`display=standalone`、192/512アイコンは宣言通りのPNG。HTMLの `apple-touch-icon` 180pxも実寸一致。実iPhoneのインストール操作そのものは未確認。
- `tests/beta178_pwa_worker_browser.py`: 公開workerのSITE固定値を架空127.0.0.1だけに置換し、ChromiumとLinux WebKit 26.5 headless WPEの実service worker処理をlocal HTTP fixtureで検証。旧βcacheに架空の古い画面とAPI応答を入れ、activateでβprefixだけ削除・無関係cache保持。古い画面は出ない、GET APIの503応答はoffline HTMLに置換されない。ナビゲーション503/接続切断では `インターネットに接続できません。` の静的shell、`no-store`、query/fragment消去、最新内容へ再試行、cacheに個人画面は保存されない。両エンジン合格。
- Chromiumの `context.set_offline(True)` 明示オフライン模擬もshell→通信復旧→最新版に戻ることを確認。Linux WPEで `set_offline(True)` のナビゲーションは `WebKit encountered an internal error`。別の最小worker（ナビゲーションには常に固定HTMLを即返すだけ）でも同じエラーを再現したため、WebKitの明示offline模擬は未確認とし、サービス障害/接続切断の試験と区別する。実機Safari/PWA機内モードとOS通知音の確認が必要。
- 新たな再現可能なアプリ不具合は見つからず、公開β178を変更しない。通常版・DB・Authや利用者の設定への変更なし。

再現: 公開の `sw.js`、`manifest.webmanifest`、192/512 pngを保存したディレクトリを指定。
```
SAKURA_TEST_CHROMIUM=/path/to/chromium python tests/beta178_pwa_worker_browser.py /path/to/public-assets chromium
python tests/beta178_pwa_worker_browser.py /path/to/public-assets webkit
```
