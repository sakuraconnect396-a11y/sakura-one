# 予定メモ v2：β270 実保存接続の事前確認（12/27 22:45 JST）

## 現況・確認済み
- 本人が望むのは架空デモではなく通常βでの永続保存。β270で自由な予定名・時刻・任意関連選手・上下カレンダー・詳細編集の操作を完成させ、架空デモを公開。22:34に公開デモで実Chromeから架空の「18:00 個人 テスト」を登録し、月間と日別に反映を確認。実アプリはOFF。
- 読み取り専用でβ専用 Supabase sakura-one-beta (ueyiqauadzsghsvwchhj) を確認、ACTIVE_HEALTHY・PG17.12。private.coach_lesson_bookings_v1/v2 と公開 v2 read/one/write RPC は全て未作成。実ユーザー行を読まない。
- 依存：public.teams.id はuuid PK、public.athletes.team_id/id uuidかつ複合UNIQUE、name/status は text・status active/paused/graduated/withdrawn、public.team_members(team_id,user_id,role) PK・roleはcoach/athlete/parent、auth.sessions.id/user_id uuid、not_after timestamptz、auth.uid()/jwt() stable。4表RLS有効。private は authenticated USAGE可・anon不可、両者CREATE不可。v2の最小カタログ依存とは整合。これは実環境の全RLS性能や復元可能性を証明するものではない。
- オーナーPCのバックアップを本人が担当（12/17本人「バックアップはパソコンでするからそれ以外をお願い」）。12/27 18:49 の別チャットでも帰宅後取得・隔離復元が残る旨、最新PR #118 の docs/v1-integration-261.md も明記。現時点でPC接続と復元結果の証拠を確認できず。Supabase健康状態やカタログ、Gitの履歴、静的サイト版、架空PG試験を実DBのバックアップとみなさない。

## 接続の順序（実施はCodex/チャッピーと要調整）
1. **PCバックアップ・隔離復元**：#118 docs/v1-return-249.md の既存手順1〜4（版指定のみ最新に更新）を使う。DB・ロール・Storage本体・Auth設定を保護、ハッシュ、件数/参照/アカウント・再ログインを照合。生徒の実データ・秘密はGit/チャットに保存しない。回復可能でなければ停止。
2. 最新の隔離復元DBで実カタログ/権限を照合し、レビュー草案 `drafts/coach_lesson_memos_270_review.sql` SHA256 6ec556d70519d383fa9d849571b4e569555ec80b54dbf3de13853dd0beaeb7f3 のv2**のみ**を対象にする。v1旧候補と同時適用しない。旧DBで未適用でも現在の依存が変化したら停止する。実環境への適用は明示承認後。
3. 架空の独立コーチ・他コーチ・選手・保護者・他チーム・失効・匿名アカウントで正/負のREST/RPC試験。直接private表を拒否。メモが表示されるのは作成コーチ本人だけ、入力名・時間・任意選手・編集/取消・保存結果不明時に二重登録しない。既存の定例/チーム予定・出欠/日誌/月謝・権限不変。実生徒への通知なし。
4. 既存画面の最新βを照合してフラグを有効化した候補に exact auth gate20・三役の日付/権限試験と物理端末確認。別承認後にβ限定で公開。通常本番未変更。実DBを使う最初の試験も本人許可の専用架空アカウントのみ。
5. **切り戻し**：有効化に問題があればフラグOFFの直前承認済み配信に戻す。確定済みメモが存在する可能性があればDROP/DELETE/前ダンプで上書きは禁止。読み書きを停止する別承認済み権限措置をCodex/チャッピーが確認、保存記録は保全したまま復旧を判断。SQLの権限変更、DB移行、費用、通常本番はこの事前確認で実行していない。

事前確認に用いる読み取りSQLは `scripts/check_coach_memo_v2_live_gate.sql`。結果が「依存一致」であってもバックアップ/復元・実権限・本人承認は別途必要。
