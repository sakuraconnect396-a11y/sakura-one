# コーチ専用の個人レッスン予定メモ（隔離確認用）

このブランチでは、下記の旧日程調整案を使わない。公開・実DB適用は行わない。

- コーチ画面で日付を選び、選手、開始・終了時刻（日本時間）、場所、メモを保存する。対象選手を訂正する場合は全員表示で編集する。
- 上下の「17:30 個人レッスン」を押すと詳細を再取得する。取消後は両カレンダーから消える。家庭側の回答、通知、共通予定への転記はない。
- private.coach_lesson_bookings_v1 と coach_lesson_ で始まる専用RPCを使用する。現所属と有効なセッションを持つ作成コーチのみ取得・更新できる。旧RPCには接続しない。
- SQL案は空の隔離DB用。既存予約の移行や旧SQLへの上書きには使わない。デモ画面は架空データのみで永続化しない。
- 検証には tests/private_lesson_booking_native_v1.cjs と tests/private_lesson_{booking,demo}_browser_v1.py を使う。

---

## 旧仕様の記録（以下の試験結果・操作手順は現行候補には適用しない）

# β版内の個人レッスン確認画面（架空データ専用）

2026-12-27 11:37 JST 代表「ベータ版もやろう！」「Googleカレンダーのような機能もよろしく！」。#119の個人レッスン予約UIをそのまま使用し、実際のβ DBへは未接続の確認画面を用意する。実際のアプリβ249 (source 728ac015...) の index/manifest/SW/既存資材は変更しない。Googleとの連携なし。

- URL予定 /demo-private-lesson-v1.html 。上部に確認専用・架空データ・実際の予約にならない旨を常時表示。
- 月移動、今日、日付タップ、該当日の個人レッスン登録・内容閲覧。候補日を複数提示、選手/保護者が希望、コーチ承認後にカレンダーに緑の「個別」・時刻を表示。コーチ直接登録、変更・取消、重複防止。子の選択、役割切替。試用を初期状態に戻すボタン。
- 公式祝日データはβ249と同じ1067件を生成し、祝日/日曜赤・土曜青、季節行事の自動表示なし。2028以降は未公表のため推測しない。
- Mock専用、ユーザーの入力をローカルブラウザのメモリ内にのみ保持、再読み込み/離脱で消える。実データの取得・実Auth・localStorage/sessionStorage・メール・LINE・決済・外部通信なし。CSP connect-src none。試用ロール切替は架空データのみ、本物の認可証明ではない。
- 320px/125% Chromium/WPE WebKitでコーチ日付→日付初期値直接確定、保護者候補選択、コーチ確定、選手親の月カレンダー反映、子の切替、祝日、リロード初期化、外部通信・永続storageゼロを確認。ユーザー資料/実アカウント/実DB/通常本番不使用。
- `python scripts/prepare_private_lesson_demo_v1.py <exact-beta249-dist>` で5ファイルのみ追加。index SHA256 33fcd6200b65547a26594f69f823c73a0de677f4d27201779d7d05b9816bdf4f 維持。実予約の接続は#119の別承認・保全/隔離復元・権限試験を終えた後。今の正式版完成条件には加えない。
70fe2f605ca1dd2e96bcbc532fa369dbe79c17c9e9a0e6790add689e61ff9120   demo-private-lesson-v1.html
3126ad036efcd5e74d9fec9e7ff94013e847fa9f5d201008a62cea7eb1ad998e   demo-private-lesson-v1.css
177e00e26c223b303074316f4ebab2902dc6b198567158dd030a1bd87f55da34   demo-private-lesson-v1.mjs
080d0ed770f129b5dcc317324e5c8224c0d552058a670816687ec013114ca487   private-lesson-booking-v1.mjs
f231d9cc5503a503520215374ba41672f2861f4198c93747149ab1e803a39447   demo-lesson-holidays-v1.mjs
