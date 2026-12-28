# β192 成長レポート「自己ベスト更新」の表記統一
β191の既知種目名・期待単位での競技記録/PB表示統一を、月間・年度の成長レポートの自己ベスト更新回数にも適用。元記録や目標、標準記録、達成通知、公開設定、サーバー側ランキングは変更しない。
- 旧β191: 架空選手の11月の「１５００Ｍ」、12月の「1500m」「1500.」「1500」、走幅跳び/走幅跳が別集計で、12月の自己ベスト更新回数は1回と誤計算。既知名・単位で統一、同じ日ごとの最良記録を選んだうえで以前のPBと比較し3回となった。
- 5000mと5km、単位不一致・未知名の区別はβ191表示グループと一致。承認待ち・非公認・追い風上限超過・無効数値をPB集計対象としない。既存の最初の記録は更新に数えない定義、月/年度、他集計、日誌/権限、記録元表記は維持。説明を追加。
- 実β191 現行Sites source 1c5d94791eb4d38eb701504fca9ae88ea7f13755、HTML SHA256 614a97bf98c89723e69dbbea0505a47532f2c1ebdb187fc0e119a9708d8a942e、復元版 appgver_d0b3ab8cc8ec81918c6dbadc256cfcf6。候補HTML SHA256 d8a5dff2deb59bcf68534215d3ba690b9424b67a7d0254036f8984b4937d4e40。PR sourceとSites source別。
- `python scripts/prepare_beta192_growth_report_alias_v1.py /path/to/beta191/dist` で同じ候補を生成。 `SAKURA_TEST_CHROMIUM=/path/to/chromium python tests/beta192_growth_report_alias_browser.py /path/to/dist` Chrome（旧/候補）とLinux WPE WebKit26.5（旧/候補）、320px125%、コーチ/選手/保護者3画面、月/年度、選手切替、ログアウト。β146目標・標準フォーム/カード 3role、β191競技記録入力・PB・親閲覧回帰Chrome合格。
- 選手公開競技ランキングの候補は別のレビュー専用SQL（未適用）。目標/大会標準のサーバー達成履歴・通知 `private.check_development_038` は旧表記完全一致に近いロジックのため、別途paired検証が必要。表示だけで達成通知と不一致を生まないよう今回は変更しない。
- 実Auth/実機未検証。既存DB/API/RLS/実アカウント/通常公開/費用変更なし。
