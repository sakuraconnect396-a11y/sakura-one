# UX348 コーチの月別練習メニュー一括編集の誤保存を防止
2026-12-31、独立レビュー候補のみ。既存β314・本番・Codex正式候補の変更なし。

## 再現と修正
架空12月の下書きを開き、内容を入力。月切替で2027年1月の別メニューが表示されても、従来の一括編集フォームは12月のままで「保存」が有効。架空RESTで12月の条件付きGET/PATCHが1件ずつ実際に進行することを確認（1月行は不変）。現在表示している1月の保存と誤認し得る。

変更後は編集中の年月と月間表示の一致を確認し、異なる月または週間表示では保存ボタン・submitを停止。一致しない状態からの確認GET/PATCHは各0件。入力はそのまま保持し、黄色の通知で元の月を明示、「編集中の月に戻る」1タップで月間表示へ復帰。元の12月の入力を明示的に保存すると従来どおり条件付きGET/PATCH各1件。別の月の下書きを開くときの既存破棄確認（取消・承諾）は維持。権限エラー時は旧フォームを消去し、同じフォーム世代の処理のみ継続させることで、権限エラー後に返った旧確認GETからPATCHが進まない。既に送信した保存の取消を保証するものではない。別月移動前に明示的に開始した同一フォームの保存処理は既存どおり。

画面表示上の防止策であり、DB/RLSや認証、既存条件付きGET/PATCHの内容、個別編集・月コピー・一括貼付処理を変更しない。選手・保護者には管理画面を出さない。永続下書きの追加なし。適用先の既存コードと権限の最終統合確認は別途必要。

## 再現用
- 基点 UX347 index SHA256 `689ffa28e116817abc4b02b5700577fd3b694e40585ae1ef3942807dfea5bca6`
- `python -O scripts/prepare_ux348_planner_bulk_month.py <review-dir>`
- 最終 index SHA256 `569a27fb2c48fcfaeff6041a18e1659761751b8282b9ce9b13d43ff73ac2a17a`
- 89ファイル isolated review artifact SHA256 `4ef58a50f0b8b6fc72fe709537f46c598e9e029e855718c40da7bcbb103da9aa`（完全配信物ではない）
- `tests/ux348_planner_bulk_month_browser.py <dir> [--baseline]`、Chromiumと `SAKURA_TEST_ENGINE=webkit`。3役×320px/125%・390px/200%×2エンジン、新旧各12経路。基点では4コーチ経路で誤月GET/PATCH各1再現。新では不一致時0、正しい月で1、週間表示、復帰、破棄確認、権限拒否+遅延確認、ログアウト。390px/200%のChromium画像で警告・年月・戻るボタンの全文可視を確認。実iPhone確認ではない。
- UX331ページ重複安全確認・β289練習予定一部通信失敗を両エンジンで再検証。
- 既存 `training_planner_browser.check_copy_and_bulk_edit` を `diary_calendar_browser.fixture`（架空coach）で起動し、一括編集の既存部分成功/競合ストップを新旧双方でChromium/WebKit確認。
- Python -Oで改変基点拒否。全ブラウザをOS隔離 `unshare -Urn`（ルーティングなし、loのみ）かつfixture全通信interceptに閉じ込め、実サービス通信0。
- PR #125 a5276f2、4つの外部チーム画面overlayの対象文字列にplannerEdit/期間/一覧処理の一致なし。意味的権限統合は別途検証。#124以外を変更しない。
- 最終候補のexact Auth release gate Chromium/WebKit各10、20/20合格。最終ハッシュは上記と一致。lo送受信0 bytes。実メール・端末・本番DBは未確認。
