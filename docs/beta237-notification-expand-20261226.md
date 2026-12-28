# β237 通知一覧を読みやすく（3役割共通）

β236 source `63c577dd2766cefd3856b20bb33dfa0fe2e9e369`、index SHA256 `73e59b521cbfd194343ae27a897b8c900dbb51f065b58cf9be52616c75cfefa8` を基点。長文通知を開くと省略文＋全文が二重に表示され、過去の通知を取得・他の通知を既読にすると展開が戻る問題を旧版で確認。

- 長文は閉じた時だけ省略文を表示、開いた時は全文だけ。開閉の文言を明示。
- 同一の取得済み一覧内で展開中の通知IDだけ保持。ページ追加、既読確定の再描画でも開いた状態を維持。再読込・エラー・権限失効・ログアウトで新しいリストとなり展開をリセット。本文やIDの永続保存はしない。
- 既読カードを薄いピンク、未読は少し濃いピンク＋既存の左線/未読ラベル。三画面の視認性を統一。新規API・既読処理・権限・既存の失敗時全消去を変更しない。

## 再現と確認
`python scripts/prepare_beta237_notification_expand_v1.py <beta236-dist-copy>`。旧モジュール・デモを保持、indexと新規 `parent-inbox-237.mjs` のみ。候補 index SHA `479d065a1322ae80cd5a60f9f51dca886726f0bc9cfd60de33bc6cf45146ddd7`、module SHA `5ec836c7f8848e54a9e51d79affaac6f7ce141c8285a1c462f8198e687554fe1`、全dist artifact SHA `c89f7b051923e467154875a2cd0a8b77e477bd777121c44048c623920231be32`。
`tests/beta237_notification_expand_browser.py` 旧版でコーチ/選手/保護者の重複・ページ追加時閉じる問題再現。新候補 Chromium/WPE WebKit 26.5 (320px/125%) で全3役割、重複なし・ページ追加/別行既読・開閉・色・再読込・403・ログアウト・既読書込み1回・横幅成功確認。実Auth/DB/実ユーザー/通知送信なし。
公開前に必須認証ゲートの最終結果を確認する。#118 β235統合候補はレビュー専用。次回統合時にβ236/237差分を確認し、実DB/本番を変更しない。

## 公開結果
18:51 JST Chromium/WebKit mandatory auth gate 10×2 files PASS、既存通知β212両エンジン全3role・β87 Chromium全3role/デモ/105件/keyset/権限・異常応答/既読再送防止回帰成功。ユーザーの「進めよう！」を受けて通常β反映の範囲で公開。source `0a72b3ee10e1c662903d52b24655e3a36ff555c3`、saved version `appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_8e260503ae8c8191b618a793a8e372b7`、deployment `appgdep_6b2f8e5176b8819191ca24511c572432` succeeded。公開HTMLと新moduleが検証済みのバイトと完全一致。実DB/実Auth設定/実通知/通常本番/費用変更なし。
