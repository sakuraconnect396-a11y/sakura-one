# β254：コーチ限定の個人レッスン予定メモ（隔離候補・デモ）

代表 12:29「個人はコーチ画面のみ」、13:30「さっきのCodexには送ってない／できるならモコがやって」。既存Codex候補 b3b3a65456692ca5e24bf963762feb2b35d33283 を精査・再利用、旧3役割予約候補は統合しない。
- 作成者コーチのみの別private表/RPC。日付・対象選手・日時・場所・メモを登録し、上下カレンダーの「17:30 個人レッスン」から閲覧・変更・取消。選手/親にはマーク・登録ボタン・RPC呼出なし。チーム共通予定や出欠・月謝・記録に書き込まない。通知・候補提示・家庭回答・決済なし。
- 現所属coach role、active対象、session、他チーム/他coach拒否、stale revision/安定ID、重複競合、通信切断時readbackのみ。実DB未適用。独立局所PG17.12で他coach/選手/保護者/他team、直接表、匿名/anonymous JWT、期限/削除/別人session、role失効、revision/競合/再送を検証済み。
- β253、週次初版β254の両隔離ブラウザ候補でChromium/WPE WebKit 320px125%（上下マークを実tap、登録・詳細・更新・取消、ACK失敗readback、role分離、失効/欠損RPC時に表示消去）合格。最新 β254 週次最終候補への再適用は以下の2つのscript。
- `scripts/prepare_beta254_coach_week_v1.py` を正確なβ253 distに実行し、続けて `scripts/prepare_coach_lesson_candidate_beta254_combined.py`。両方の元hashと5デモ資材の元hashを厳密チェック。合成確認用 /demo-private-lesson-v1.html の旧3役予約版4資材をコーチ限定CRUD版へ置換、公式祝日map不変、リロード初期化、永続storage/外部通信ゼロ。実アプリID/ABIは旧勤務記録・Authと分離。未接続RPCでは実サービスの登録UIを表示しない。合成確認デモは実際のレッスン保存ではない。
- 実DB SQL草案 `drafts/coach_lesson_memos_254_review.sql` SHA256 a06b2dabcb5201bd334dddbef8aec9951b2e5fa1a628b46fc3e6c6b1b8100380。実DB移行は別承認、PCバックアップ/復元、権限確認後のみ。通常本番、実通知、実データ、費用変更なし。正式版既存の完成条件には追加しない。
- index最終候補 SHA256 261676117ab99a5f8ea4f697f4513bb00760c0d40941f24750a5f9f218febe2c。
