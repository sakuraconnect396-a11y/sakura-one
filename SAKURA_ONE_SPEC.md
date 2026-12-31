# SAKURA ONE 開発引き継ぎ仕様書
2026-12-11 時点。会話で合意した要件・報告された作業を整理。稼働中DB・公開サイトの完全監査ではない。

## 1. 目的・環境
- 全国の陸上クラブ向け独立ブランド。全陸上種目を均等に扱う。最初は SAKURA GROW UP で試験運用、将来 iOS/Android ストア配信・一般販売。開発費・維持費は0円。Supabase無料プラン、GitHub Pages無料公開、無料枠またはローカル検証のみ。費用が発生する場合は事前にオーナーへ相談する。2027年4月のクラブ本格運用は目標案であり確約ではない。
- 黒・白・ピンク、桜ロゴ、スマホ優先、日本語。現状はPWA。GitHub: https://github.com/sakuraconnect396-a11y/sakura-one ; 公開: https://sakuraconnect396-a11y.github.io/sakura-one/ 。Supabase project sakura-one、無料プランとして開始。URL: https://svpuclllwqcyqyvfsrse.supabase.co （0.22 HTMLから確認）。公開キーは既存コードを参照。秘密情報は引き継がない。
- 0.19までlocalStorage試作（旧キー sakura_one_02）。0.20ログイン・所属取得、0.21選手CRUDのクラウド連携、0.22招待機能を追加したと報告。コーチログイン、テスト選手登録、再ログイン後の表示をユーザーが確認。別端末・他ロール・負の権限テスト未完了。0.22はアップロード済みだが Pages deployment #28 がHTTP500で失敗し再実行Queuedまで確認。公開成功は未確認。ローカル0.22 HTMLとsw.jsの存在確認済み。新規アカウント作成UIは未実装と報告。

## 2. 合意済み機能
### アカウント・選手
コーチ、選手、保護者。ログイン後は実際の権限で表示し、自由なロール切替や体験選手選択を廃止。コーチが選手登録し、生徒用/保護者用招待コード（7日、1回、取消可）を発行。保護者は兄弟姉妹を一アカウントで切替。チームごとに拠点、クラス、グループ、種目、性別等を設定。複数選択タップ式フィルタ、お気に入り、人数表示。在籍・休会・卒業・退会。退会時は個人データをCSV/JSON/PDF等で外部保存できるようにし、履歴保持とアクセス停止を両立。退会後の公開記録は同意・プライバシー方針が必要。
### 練習
日付カレンダー、メニュー作成・コピー・編集・削除・下書き・公開。全体/対象者指定配信。選手・保護者は対象分のみ。日誌に予定メニュー取り込み、実施内容、タイム、距離、練習強度・練習前疲労度（各10段階、日誌の体調入力は廃止。朝のコンディションの体調と過去の日誌の体調は維持）、睡眠、天候、任意体重、コメント。時間と負荷は初期OFF、クラブが有効化し時間計測基準を設定。項目カスタマイズと履歴維持。日週月年の走行距離・グラフ、チーム/個人距離ランキング。距離目標は不要、年/月目標は自由記述。AI分析・助言は将来機能、未実装。未成年の体重などの閲覧範囲は再検討。
### 競技記録
全種目のタイム・距離・高さ・点数、風、公式/参考記録。選手/コーチ登録、コーチ承認は初期ONでクラブ設定可、コーチ直接承認、重複防止。PB・現役ランキングは在籍のみ（休会除外）、歴代記録は卒業/退会も含める方針だが公開同意が必要。性別・学年・種目フィルタ。手入力先行、CSV後日。予選決勝等の区別、風条件・種目正規化は未完成。
### 出欠
通常は参加予定。不参加ボタンと理由。次回練習を動的表示、予定変更・取消。選手/保護者回答、コーチは誰がいつ変更したか確認。大会と通常練習重複時の欠席理由、振替は別管理、大会/合宿出欠。イベント対象選手登録の自動化は未完成。
### 月謝
固定コース月額、兄弟等個別割引、現金手渡し/銀行振込。方法別締切（当月/前月指定日、月末、期限なし）。毎月自動生成を目標。コーチ受領確認で支払済み、取消、兄弟同方法まとめ確認。未確認通知は方法別、保護者・コーチ向け。月/年集計、履歴。決済代行なし。現状の自動生成スケジュール、兄弟自動識別、監査履歴は未完成。
### 連絡
全体/グループ/個別チャット、既読・未読、編集・削除。個別は初期OFF、コーチから保護者/コーチへ開始、選手との個別は不可。投票は複数回答、匿名、期限、締切、回答取消。ノートはコーチ作成編集削除固定、ルール等を共有。アルバムはチーム内限定の写真動画、複数アップロード、圧縮、コーチ投稿・削除と選手/保護者閲覧。専用の撮影同意設定は設けず、チームの注意事項をノートで周知する（2026-12-25本人決定）。外部共有なし。通知設定、アプリ内通知とプッシュ。未成年保護・同意実効性を確認。

## 3. DBインベントリ（会話で実行済みと報告、実物を照合すること）
全てpublic、UUID主体。team_idでテナント分離。RLSと列権限、SECURITY DEFINER RPC（search_path空）を組み合わせる設計。
|領域|テーブル/ビュー|主要RPC・処理|
|---|---|---|
|所属|teams, team_members, athletes, parent_links, team_invites|is_team_member(tid), is_team_coach(tid), create_team(team_name), create_invite(p_team_id,p_athlete_id,p_role), accept_invite(p_code), revoke_invite(p_code)|
|練習|training_menus, training_targets, training_logs|対象者RLS、下書き非公開、日誌本人/親/コーチ権限|
|記録|competition_records|check_record_approval trigger, get_team_rankings(p_team_id,p_historical=false)|
|出欠|team_events, event_attendance|can_manage_attendance(p_team_id,p_athlete_id), register_event_athletes(p_team_id,p_event_id,p_athlete_ids=null), link_event_attendance(p_team_id,p_event_id,p_athlete_id,p_related_event_id), update_attendance_time trigger|
|月謝|fee_courses, athlete_fee_settings, fee_deadlines, monthly_fees, monthly_fee_status view|generate_monthly_fees(p_team_id,p_billing_month), confirm_monthly_fees(p_team_id,p_fee_ids), cancel_fee_confirmation(p_team_id,p_fee_id), get_fee_summary(p_team_id,p_year)|
|チャット|chat_rooms, chat_room_members, chat_messages, chat_message_reads, chat_unread_counts view|can_access_chat, create_chat_room, set_chat_member, create_direct_chat, edit_chat_message, delete_chat_message, mark_chat_read|
|投票|chat_polls, chat_poll_options, chat_poll_votes|create_chat_poll, submit_poll_vote, get_poll_results, close_chat_poll, get_poll_voters|
|ノート|team_notes|update_note_time trigger|
|アルバム|team_albums, album_media, media_consents|can_upload_album_media, reserve_album_media, can_delete_album_media, remove_album_media_record, set_media_consent, check_album_storage_limit, get_album_storage_usage|
|通知|notifications, notification_settings, reminder_history, push_subscriptions, push_delivery_queue|mark_notification_read, mark_all_notifications_read, generate_daily_reminders, claim_push_deliveries, finish_push_delivery, recover_push_deliveries, cancel_invalid_push_deliveries; 各通知trigger|

### 主要カラム・列挙値（実DB優先）
- teams: id,name,created_at,record_approval_required=true,direct_chat_enabled=false,album_member_upload_enabled=false,album_storage_limit_bytes=104857600。
- team_members: team_id,user_id,role(coach/athlete/parent),created_at; 複合PK。athletes: id,team_id,user_id nullable,name,grade,event,status(active/paused/graduated/withdrawn),created_at。parent_links: team_id,athlete_id,parent_user_id。team_invites: id,team_id,athlete_id,code,role,created_by,created_at,expires_at,used_at,used_by,revoked_at。
- training_menus: id,team_id,training_date,detail,notes,draft,created_at。training_targets: team_id,menu_id,athlete_id。training_logs: id,team_id,athlete_id,log_date,weather,detail,times,distance_km,intensity,fatigue,condition,sleep_hours,weight_kg,duration_minutes,comment,custom_fields,created_at。
- competition_records: id,team_id,athlete_id,competition_date,competition_name,event,result_value,result_unit(seconds/meters/points),wind,official,approval_status(pending/approved/rejected),created_by,approved_by,approved_at,notes,created_at。
- team_events: id,team_id,title,event_type(practice/competition/meeting/other/makeup/camp),event_date,end_date,start_time,end_time,location,notes,attendance_required,cancelled,created_at。event_attendance: team_id,event_id,athlete_id,status(attending/absent/undecided),reason,updated_at,updated_by,related_event_id。
- fee_courses: id,team_id,name,monthly_fee,active,created_at。athlete_fee_settings: team_id,athlete_id,course_id,discount_amount,payment_method(cash/bank)。fee_deadlines: team_id,payment_method,deadline_type(specific_day/month_end/none),month_offset(-1/0),deadline_day。monthly_fees: id,team_id,athlete_id,billing_month,course_name,base_amount,discount_amount,amount generated,payment_method,due_date,payment_status(unpaid/paid/waived),paid_at,confirmed_by,notes,created_at。
- chat_rooms: id,team_id,name,room_type(team/group/direct),created_by,archived,created_at。chat_room_members: team_id,room_id,user_id,joined_at。chat_messages: id,team_id,room_id,sender_id,body,created_at,edited_at,deleted_at。chat_message_reads: team_id,room_id,message_id,user_id,read_at。
- chat_polls: id,team_id,room_id,title,description,multiple_choice,anonymous,closes_at,closed,created_by,created_at。chat_poll_options: id,team_id,poll_id,label,sort_order。chat_poll_votes: team_id,poll_id,option_id,user_id,voted_at。team_notes: id,team_id,room_id,title,body,pinned,created_by,created_at,updated_at。
- team_albums: id,team_id,room_id,title,description,event_date,created_by,created_at。album_media: id,team_id,album_id,media_type(photo/video),storage_path,thumbnail_path,file_name,file_size,caption,uploaded_by,created_at。media_consents: team_id,athlete_id,parent_user_id,internal_photo,internal_video,external_photo,external_video,updated_at。
- notifications: id,team_id,user_id,notification_type,title,body,reference_id,read_at,created_at。notification_settings: team_id,user_id,notification_type,enabled。reminder_history: team_id,user_id,reminder_type,reference_id,reminder_date,created_at。push_subscriptions: id,user_id,endpoint,p256dh,auth_key,device_name,enabled,created_at,updated_at。push_delivery_queue: id,notification_id,subscription_id,status,attempt_count,next_attempt_at,processing_started_at,sent_at,last_error,created_at。

## 4. セキュリティ・未完了事項（優先）
- Phase12のRLS・anon関数権限・バケット確認の最終結果はユーザーが確認せず進んだ。anon/PUBLICテーブル権限の途中チェックのみ0件報告。postgres default privileges変更、supabase_realtime publish insert/update限定を実行済みと報告。実DBで再確認。拡張関数を一括で無効化しない。
- athletesのINSERT列権限を最小化。退会/休会時のmembership/parent_links/chat access・招待失効を設計。親が複数選手を持つケースを壊さない。ランキング歴代公開・未成年同意、体重情報、グループ脱退後通知、複数ロール、匿名投票の秘匿を検証。ビューはsecurity_invoker確認。RLSとRPCの実アカウント負テスト必須。
- アルバムprivate bucket候補 sakura-albums。現段階は1MiB/正規化JPEG、100MB/チーム暫定上限、その他の画像形式・動画は安全検証後。申告サイズだけで容量計算している問題、実byte検証、アップロード完了状態、所属/範囲認可、削除競合、署名URL廃止を改善。
- pg_cron daily reminders 0 0 * * * (UTC想定9時JST)、push maintenance */5 * * * * と報告。月謝自動生成は未設定。通知対象と重複防止を検証。
- Edge Function send-push は初期テンプレートのみデプロイと報告。iPhone貼付失敗でPC作業へ延期。VAPID secrets登録済みと報告、外部生成の試験鍵なので本番前にローテーション。PUSH_WORKER_SECRET未設定。実worker、endpoint allowlist/SSRF防止、認証、service-roleサーバー限定、配送直前権限確認、再試行、SW購読、スケジュールが必要。秘密値を要求・記録しない。
- 本物の生徒/保護者データを投入しない。テストチーム SAKURA GROW UP TEST と架空選手で確認。実データ移行は承認後。

## 5. 推奨開発順（引き継ぎ時の提案）
1. GitHub現行main、公開版、0.22招待実装、DBスキーマを確認。差分とデプロイ失敗を調査。秘密を除いたschema-only migrationを整備。
2. ログイン、招待発行/取消/受諾、新規登録・メール認証・パスワード再設定、保護者複数選手、別チーム遮断を検証。デモと本番UIを分離。
3. 練習メニュー/日誌、記録/ランキング、出欠、月謝を順にクラウド接続。各機能で読み書き・失敗時表示・権限テスト。
4. チャット、投票、ノート、アルバム、通知を接続。退会/エクスポート、バックアップ、監査、同意、データ削除を整備。
5. 試験運用、iOS/Android端末テスト、アクセシビリティ、プライバシーポリシー・利用規約、費用・容量試算。ストア方式（例: Capacitor等）は未決定、要比較・承認。

## 6. 最初のCodex依頼文
AGENTS.md と SAKURA_ONE_SPEC.md を読み、現行リポジトリを監査してください。0.22の招待機能と公開状況を確認し、既存仕様を壊さず次の開発計画を提示してください。可能な範囲でテストを実行し、招待・権限の問題を修正するPRを作成してください。本番DB変更・公開・秘密情報取得は無断で行わず、必要な場合は手順を提示してください。実行できなかった検証は明記してください。

## 7. SAKURA GROW UP 試験運用に向けた更新
- 0.25：アカウント登録・招待参加、コーチ向け練習メニューの下書き管理を公開。クラブ内での使いやすさを最優先し、全国販売は実運用で選手・保護者の評価を確認してから検討する。
- 0.26：コーチ向けに月間一覧を初期表示とし、週間一覧・カレンダー、日付移動、全文表示、本文から判定した種別の色分けを追加。表計算からの日付・練習内容・備考の貼り付けと、翌月へのコピーは確認後に新規下書きとして保存する。
- 次の練習メニュー要件：手動での種別指定、選手・グループ・チームの絞り込み、選手・保護者向けの月間配信。実DBの対象者の表現とRLS、独立したアカウントでの許可・拒否を検証する。
- 0.27：表示中の月の下書きを同じ画面で編集し、変更した項目だけ順に保存する。更新前に同じ項目の変更を確認し、競合・通信失敗時は後続の保存を中断して状況を表示する。
- 0.28：練習メニューの年月指定移動と今月への移動、任意の年月への月間コピーを追加。コピー先に存在しない日は確認欄に件数を表示する。
- 0.29：個別の練習下書きで種別を選択可能。既存の本文列の先頭に種別を明記する形式とし、月間コピー・一括編集でも明記済みの種別を維持する。
- 0.30：コーチ向けクラウド選手一覧に氏名検索・学年・種目・在籍状況の複数選択フィルターと件数表示を追加する。
- 0.31：正式ロゴの既存PNGをそのまま使った白基調のログイン画面と、パスワード表示切替を追加。ログイン・新規登録・端末内デモの導線を維持する。
- 0.32：同じログイン中に発行した招待コードは、選手一覧を再取得してもコピー・取消ができる。コードはブラウザの永続ストレージに保存せず、ログアウト時に消去する。
- 0.33：ログイン画面のロゴで白い外周背景を透過し、左上の流線がつながるように修正する。元のロゴPNGとデモ表示は維持する。
- 0.34：新規登録時に入力した招待コードを同じタブ・同じメールアドレスでのログイン後に引き継ぐ。参加は本人のボタン操作で確定し、コードは認証リクエストや永続ストレージに含めない。

## Ver.1.0 scope decision — 2026-12-31

端末へのWeb Push通知はVer.1.0の完成条件から外し、Ver.1.1以降へ延期する。既存のPush用テーブル、関数、Edge Function、Service Worker handlerは削除しない。Ver.1.0のService Workerでは受信Pushを表示しない。本番での配送停止は別途、実送信経路と保留キューを確認したうえで所有者承認を得てから行う。

アプリ内 notifications と未読表示、日次リマインダー、GoTrueの登録・確認・復旧メールはVer.1.0で維持する。通知行や既存購読・配送履歴の削除は禁止する。Push停止のために notification_preference_check を止めてはならない。
