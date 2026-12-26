# β243候補：予定カレンダーを先に表示

12/27 07:23 JST、代表「モコは見やすい、使いやすく改善していけばいいよ」。公開β242 source dc10d9877aefbf19f7dbaafbe7bd429129285b39 を基点。正式版の認証・バックアップ・権限移行とは分離。

- 架空の大会8件のある月で、旧β242は全大会カードの後にカレンダーがあり、スマホでは長くスクロールする必要があることをコーチ・選手・保護者で再現。
- 三画面共通でカレンダーと選択日の予定・出欠・日誌を先に、大会一覧をその下に配置。上部の「この月の大会予定（件数）へ」と一覧の「カレンダーへ戻る」で行き来できる。未取得中は件数の確定表示なし。
- 出欠一覧から対象大会への遷移、日付タップ、月・年度切替、既存の大会詳細開閉・出場対象/未登録表示、兄弟切替を維持する。読み取り・保存・権限・通知・認証の処理変更なし。
- 再現：python tests/beta243_calendar_priority_browser.py <beta242-dist> --baseline
- 候補：python scripts/prepare_beta243_calendar_priority_v1.py <exact-beta242-dist>
- 検証：python tests/beta243_calendar_priority_browser.py <beta243-dist> （Chrome/WebKit、架空データ、320px・125%）。既存β187/204/236/240回帰、必須認証20試験に合格後のみ公開。
- index SHA256: e384a718e7210c379a4105df22a3d3fbba5904340deaeda1b6e46603a0e4020d

実環境DB、通常本番、実ユーザー、実通知、費用変更なし。実機未検証。公開前。

## 完了結果 07:35 JST

旧β242で三画面の縦位置を再現。新β243 Chromium 131 / WPE WebKit 26.5 の三画面で8大会、一覧へのジャンプと戻り、選択日詳細、出欠一覧の大会移動、選択中の兄弟・年度切替・横幅・書き込みなしを確認。既存β187/204/236/240両エンジン合格。公開用exact認証20/20合格（6/8桁含む）。

- exact artifact SHA256: 6e9cab92a9dbe4393b30fc98ff4fe20b3262d163af9f0685a3e62682e11bd256
- Sites source 6dbdb57618ad3c7e0767c4cfb23726e52b76426c、version 243、deployment appgdep_6b30411543448191ba60d8930180848b succeeded。公開GETでCloudflare注入を除くHTML全byte一致。
- 差分はindex.htmlのみ。既存sw.jsはネットワーク優先・静的ログインHTML非キャッシュのため変更なし。
