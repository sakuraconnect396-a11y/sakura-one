# β241 保護者の振り返り履歴（公開済み）

- β240公開 source `29f346c8258eb0504af8688cf15268a8b991de4a`、HTML SHA `39ffa936cb55dc59475ceae35ce35f4395204c43c4204cc59fc7532769f3994d`、旧モジュール `reflection-app-052.mjs` SHA `08eca509bbf6f9e26c56ea1d85041e018cf17436829c6838f53d06fe2553864e` に限定。
- 旧版は保護者だけ共有済み履歴204件を一度にカード化。長い一覧をスマホで扱いにくく、イベント名の取得も追加表示時に既存カード分まで繰り返す可能性がある。選手・コーチと同じ30件単位で表示し、全件数・表示件数、以前の振り返りボタン、キーボードで追加分先頭にフォーカス、開いた内容維持を実装。イベント名は三画面共通でそのページのカード分だけ取得。短い保護者履歴は重複した件数行を省く。絞り込み対象は従来の全件照合済みメタデータ。
- 既存の共有済み/提出済み条件を変更せず、本文は開くたびにscope/ID/ステータス再取得、他チーム・兄弟・タブ切替/ログアウト・共有取消・403/503・非表示回答の既存保護維持。保護者はコメント・メモ・下書き不可、APIとDBスキーマ/権限は変更なし。通常本番、実データ、Auth、実通知、費用変更なし。
- 検証済み：旧版204全カードを再現、新版204件30/60/90/120/150/180/204、本文を開いたまま追加、フォーカス、追加リスト取得なし、最新ページのイベント名取得、全件絞り込み、兄弟/ログアウト、Chromium/WPE WebKit両engine。既存親の204件/部分失敗/403/共有解除/非表示項目/遅延の回帰も両engine。選手・コーチ既存65件表示、コメント、通信断・権限、Chrome合格。残りWebKit全回帰、認証ゲート完了後に公開判断。
- 生成 `scripts/prepare_beta241_reflection_pages_v1.py`、新ブラウザ試験 `tests/beta241_parent_reflection_paging_browser.py`、従来親試験は旧版と新版両方の期待値＋全件到達テストを維持。静的index `c95d7a5fa529208f89883b41adebb42d4e1c9e4ec1b5f8c4faf8da9444abee6b`、追加module `reflection-app-241.mjs` SHA `02e3906983bdb217b2d77d974b0126a2bc4af393f8c17127fee02b7b0ac3fd2a`。旧module/demoは変更しない。

## 公開確認（2026-12-26 20:25 JST）

- Chromium/WPE WebKit両方の親204件、選手・coach65件履歴・コメント・失効に合格、β99保存（旧β240にも同等fixtureで再確認）、β101共有、β103担当、β102期限、β100設定Chrome合格。古いβ99試験が現在の `former_athlete_archive_v1` の既存profile読取を未定義として拒否したため、共通fixtureに既存の完全一致POST payloadのみ許可、架空空profile返却を追加。機能の試験条件・権限・実処理は不変。
- exact dist mandatory auth 20/20 PASS、artifact `d140cd5eeedb452f13481a1001e286e21965fa3aaa8ed922b9c8a2dc99e8b341`。Sites source `b6e392e2cb7c96dc7b0e9bdd5d61cac79e065039`、saved version `appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_1b2d1033982081919a8e76a0b01aa0f1`、deploy `appgdep_6b2fa411b9d08191a4399896e1116bf6` succeeded。公開HTMLと追加moduleを実GETして候補バイト完全一致（HTMLのCDN注入スクリプトだけ除外）。実ユーザー情報、DB/Auth/RLS/本番/実通知/費用は変更していない。実端末未検証。
