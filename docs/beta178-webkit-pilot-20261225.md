# β178 保護者試験前の Linux WebKit 追加検証

2026-12-25 13:45 JST開始。実β178の公開HTMLを再取得し、Cloudflare側の挿入スクリプトだけ除去して SHA256 `ed510b23393b99b27afd6dd70b19903a836d6ed7eaa133ac3f12aa2b70f8dad5`、checked-out source `b39fac4eb5a716ee644406727142d560b1e37034` と一致。全Auth/REST通信は架空fixtureに差し替えた。実アカウント・実データ・DB・通常版・β公開内容に変更なし。

従来のChromium 320px125%検証に加え、Safariの基盤に近い Linux WebKit 26.5 (Playwright 2336、headless WPE)で動作確認。物理iPhone/Android、iOS Safari/PWA、実際のOS Push受信音を代替する結果ではない。

## 再現

`python -m playwright install webkit`（必要なホスト依存関係が既に使用可能な環境、費用なし）。今回のheadless WPEバイナリは `ldd` で同梱 `lib` と `sys/lib` を指定した場合の依存関係が解決済み、実際に起動できた。ホスト検査は未使用GTKの2ライブラリ不足を報告したためWebKit headlessのみの環境では `PLAYWRIGHT_SKIP_VALIDATE_HOST_REQUIREMENTS=1` を指定。ライブラリの不足したバイナリを無理に起動・実OS権限を変更したわけではない。

```
python tests/beta178_webkit_pilot.py /path/to/beta/dist enrollment
python tests/beta178_webkit_pilot.py /path/to/beta/dist daily
python tests/beta178_webkit_pilot.py /path/to/beta/dist contact
SAKURA_TEST_WEBKIT=1 python tests/parent_access_browser.py /path/to/beta/dist
# 既存の架空15画像loopback fixtureを同じ実行環境で起動してから
python tests/beta155_webkit_note_gallery.py /path/to/beta/dist
```

## 結果

- Enrollment: β177 7ケース（初回参加・兄弟追加・ACK喪失・未参加・復帰失敗・ログアウト）、β178 13ケース（cold/start、所属照会・module読み込み中、誤通知・未所属・認証失敗と再試行・明示画面移動優先）、β125 3役割通知ON/OFF/ACK喪失/ログアウトのOS模擬テスト。
- Guardian access: 8区分、未連携・連携・兄弟切替・退会・失敗・権限失効・他役割。
- Daily: 3役割の保護者月謝の個別/家族・期限・読取失敗・選手非表示、予定出欠と不明状態、新旧月の練習日誌、選手/親の自己ベスト・目標と子供切替。
- Contact: 3役割のchat下書き・権限・受信/送信・既読、投票状態/失敗からの復帰、保護者105ノート・ページ移動・失効。
- Gallery: WebKit実ループバックJPEG Blob送受信、架空15枚（16枚拒否、ACK喪失後再送なし、5/10/15枚表示、対象権限/失効）、画像展開・読込制御・ログアウト3役割。

上記は合格。新たなUI修正が必要な再現バグは検出なし。試験直前に不要な変更を行わず、公開β178を維持する。実保護者の本人認証・子供の表示範囲、実iPhoneホーム画面・通知音、完全バックアップは引き続き実確認が必要。
