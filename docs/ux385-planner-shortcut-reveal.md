# UX385: 予定画面から練習メニュー設定・表貼り付けを開けるようにする

## 再現と改善
- 独立UX384（index SHA256 `2b49eb2983c5d364809a20d760844e912796d8caba66f9b81ab271e9fd053bc5`）で、コーチの予定画面を開いた直後に「⚙ 練習メニュー設定」を押す。または「予定をコピー」→「表から一括貼り付け」を押す。
- 旧版は details の open=true だけを設定し、その親 #planner26 は hidden のまま。設定/貼付欄が見えない。別の練習メニュー管理導線で親を開かない限り操作できない。
- 新版は現在のチーム・画面を確認し、親が非表示の時だけ既存 openMenuList99(getDate()) を使用。既存の日別メニューを表示したうえで対象 details を開き、summary にフォーカス・スクロールする。既に表示中なら日付・貼付内容をリセットしない。もとのカレンダー・予定管理・記録画面を維持し、アクセス制御や書込処理は変更しない。
- 新機能・DB変更・API追加なし。選手と保護者には元々このコーチ専用ボタンは出ない。

## 隔離比較と検証
架空API・実際の候補HTML、全リクエストintercept、SW block、OSネットワークnamespace loのみ・送受信0。ChromiumとWebKit、それぞれ旧/新×コーチ/選手/保護者×320px/125%・390px/200% = 24比較。コーチ旧4経路で2ショートカットとも開くのに非表示、新4経路で両方表示・フォーカス、既存設定の名称/対象種目取得、年またぎの翌月（2027年1月）での表貼付入力、表示済み親での選択日・貼付保持。選手/保護者はボタン・設定取得なし、ログアウトで入力消去。ショートカット試験の変更要求0（読み取り用RPC除外）、横方向overflowなし。実端末・実アカウントは未検証。

- 比較は同月版・翌月版の双方で実施（各24経路）。最終テストは翌月版。
- `beta310_planner_unknown_save_browser.py` は両engine（各9経路、既存結果不明・再送防止・他チームコピーを含む）、`ux348_planner_bulk_month_browser.py` は両engine各2幅合格。誤基点は Python -O でも拒否し入力不変。
- #125 head 34bde8e6 の coach_invites / external_manager / scoped_coach / scoped_makeup / stage 差分スクリプトに今回のアンカーなし。既知の2物理行競合（reset と team21/refresh21）は従来のまま。意味統合は独立して確認する。
- 最終候補 exact Auth gate 20/20（Chromium/WebKit）PASS、index SHA256 `4758544cea6035eff23d89bf84b324c7afc9b5c2a89e65bb8b4217e9281e7bf1`、98資産 artifact SHA256 `5f7570f67b867a4f4b399f69ee80b4dd069d74e47a65355a7572cfcad73a819a`。全比較・回帰・Authの計13 process終了0、OS lo送受信0。
- 再現は固定69一括→UX384→本overlay。完全配信bundleではない。変更は独立draft #124のみ。公開β314/本番/正式版 #125 は変更しない。
