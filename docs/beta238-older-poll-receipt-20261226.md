# β238 以前の投票の回答状況を確認しやすく（コーチ・選手・保護者）

β237 source `0a72b3ee10e1c662903d52b24655e3a36ff555c3` / index SHA `479d065a1322ae80cd5a60f9f51dca886726f0bc9cfd60de33bc6cf45146ddd7`。チーム投票で31件目以降に回答してRPC成功しても先頭30件の再読込だけになり、当該投票が消え未確認表示が残る問題を再現。

- 既に開いていた以前の投票の回答・締切確認では、所属確認済み同一チームの一覧を初ページから読み直し、対象に戻る。既存ページ境界、順序、重複、匿名集計、アクセス権検証を全て維持。
- 送信結果不明で「投票の状況を確認する」を明示操作した時も、表示済みの古い保留対象を既存RPCで読み直す。再送・新規書込みなし。
- 最大10ページのみ。同じ投票IDの既存保留操作と取得した回答/締切が一致する時のみ確認メッセージ。未回答絞込で回答済みになって隠れる場合はフィルタへ焦点移動。不明・403/503・一覧異常時の既存の安全な非表示と送信ロックを維持。
- お知らせ・投票・旧チャット機能を持つ旧モジュールを残し、新モジュールを使用。実Auth/DB/RLS/実通知/通常本番変更なし。

再現: `python scripts/prepare_beta238_older_poll_receipt_v1.py <beta237-dist-copy>`。index SHA `037a55d3c96f122989fd709110403742cac25cc30d941fcb0a517296a8ce4950`、team-notes-238.js SHA `d6d1dd3505ee64e072c72938f47d30d66f21db40027e4fb477d15526ab190d12`、dist artifact SHA `bf38da6842260f2bd4e8f92f99b0c3f982c28c13d0d7a90381eb19fb88c4d79f`。JS構文成功。
`tests/beta238_older_poll_receipt_browser.py` 三画面旧版65件で以前の投票への正常回答後に消えることを再現。新候補 Chromium/WPE WebKit 26.5 3role 320px/125%で以前の回答確認、通信切れで明示再取得、ページ境界、途中失敗で全消去、未回答フィルター・確認メッセージ・再送ゼロ、ログアウト成功。既存β172/205/221の3role回帰成功。追加回帰と必須認証ゲートは公開前に最終確認する。
#118統合PRはβ235基点のレビュー専用、次の統合はβ236–238差分を改めて照合する。通常本番・実データ・実機通知は未操作。

## 公開結果 19:08 JST
本人の「つぎだ！」に従い通常β確認サイトに限定。Chromium/WPE WebKit認証ゲート10×2全PASS、β172/205/221/89 Chrome三役割、β176親ノート・デモ成功。新規試験Chromium/WebKit全3role（絞込含む）。exact artifact `bf38da6842260f2bd4e8f92f99b0c3f982c28c13d0d7a90381eb19fb88c4d79f`。Sites source `aee67362f173adf44ff4ded97d8b3abaa642c3c7`、saved `appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_feb5ff3992908191849ebb77546b5f9f`、deployment `appgdep_6b2f921eecb88191bdddbacbc1a500f0` succeeded、公開HTMLと `team-notes-238.js` exact一致。実Auth/DB/RLS/通知送信/通常本番・費用無変更。
