# 1.0 統合候補 β272

公開保留。#118 の 85b4e73 に #113 の f6b4eb1 までを取り込んだ。β269 の長文チャット、270 の自由名メモ、271 の合同練習名、272 の日誌共有を保持。公開βの取得物から隔離試験用の候補を作る。これを実環境に配置しない。

```sh
python3 scripts/stage_v1_rc240.py SNAPSHOT NEW_DIR --beta272
```

- 入力は scripts/v1_rc272.sha256 の43ファイル。index.html は 637d5e38edeb18cb2a5ede465172688bb7e8da80187eb0b8210af79c57663787。招待の再照合と出欠統合後は ec7af7ccc75ce8deac8ca69ea50ec9e7985a608f1da9e4979f8e195e7941a8e0。内容がずれたら停止する。
- コーチの個人予定は private-lesson-memo-270.mjs のみ。通常は data-coach-memo-v2="disabled"。旧版のSQLやモジュールは追加しない。テストでのみ有効にした。予定名は自由で、選手指定は任意。チーム予定、出欠、通知から独立する。
- 合同練習の対象指定は create_joint_v1 と joint_ids_v1 に依存する。drafts/joint_attendance_269_review.sql は架空環境専用。実DBへ適用禁止。復元先の実構造で対象の保存・読取、出欠、通知先、ビュー、取消と復旧を照合し、実用の移行案を別途レビューする。未対応環境で全員宛に切り替えない。

## 隔離した試験結果

- scripts/check_beta_auth_release_v1.py は Chromium・WebKit 合計20件合格。登録・招待・再設定・送信制限・6桁と8桁の認証コードを隔離検証。成果物 SHA256 は 461c2686dc703a6501f1f529b59b28ff1742188d224972217f4d7b465b7b686b。beta259_required_setup_browser で選手・保護者の再ログインを Chromium で確認。

- Chromium と WebKit 各8件合格。coach_memo_browser_beta270、beta271_custom_joint_calendar、beta272_diary_sharing_compact、v1_schedule_targets、joint_family_269、v1_weekly_plan、beta225_family_missing_fee、v1_invite_readback。三役で上下の予定、拠点・学年区分・個人選択の重複排除、固定3週×2人、欠席・振替承認、選手の月謝非表示、参加後の再読込を確認。参加予定は実出席に書き込まない。大会と合宿は原則参加から除外。合宿の判定は既存のポリシー試験による。月謝関連のNode試験2件合格。
- tests/v1_memo_pg_browser.py は Chromium から隔離PG17のv2関数に接続。選手指定なしで保存し、別のブラウザコンテキストで下の予定を編集。さらに開き直して上下の表示とDBの予定名・場所・メモ・版番号2を確認。通信をローカルで置き換え、実PostgRESTは未使用。
- coach_memo_native_beta270 と v1_revocation_native で本人以外のコーチ、選手、保護者、別チームのメモ拒否、親子解除との競合、兄弟の分離、退会、役割変更、月謝、失敗時の復旧を架空PG17で確認。実環境の修正は未適用。

## 帰宅後の順序と切り戻し

1. 引き継ぎは未検証。管理者PCで[取得手順](v1-return-249.md)に従い、暗号化保存先・CA・読取接続・PG17・Dockerを準備。Linuxでは `python3 scripts/backup_beta_owner_v1.py /private/export --ca /private/ca.crt --prompt --rehearse`。秘密は端末内だけで入力。ハッシュ、隔離復元、ユーザーIDと所属・親子・日誌・記録・月謝の件数と参照を照合。[Storage実体とAuth設定](v1-storage-auth-recovery.md)も別途復旧確認。不一致なら停止。
2. 権限は隔離のみ合格。チャッピーが[権限手順](v1-revocation-release.md)に沿って適用履歴と構造を確認。実データの閲覧を避け、隔離環境の架空三役でRPC、ビュー、写真、解除後の古いセッションを確認。適用済みSQLは再実行しない。実変更は別承認後のみ。
3. 認証は専用アカウントでメール到達、登録、招待、再設定、再ログインを実機確認。既存利用者への送信禁止。
4. 移行・復旧は未検証。[β270手順](beta270-memo-live-gate-20261227.md)と scripts/check_coach_memo_v2_live_gate.sql で前提を再照合。隔離復元先で drafts/coach_lesson_memos_270_review.sql と実PostgRESTを検証。本人専用の権限確認と別承認まで実DB変更も接続も行わない。承認後もDB確認が先、フラグ変更は最後。公開対象の差分・認証・三役の検証後、公開は別承認。異常時は新規書込を止め、メモをOFFにし、直前の互換配信物に戻す。権限を緩めず[復旧手順](v1-rollback-runbook.md)に従い差分を保全し、別環境へ復元して照合。実DBの上書きやテーブル削除は禁止。
