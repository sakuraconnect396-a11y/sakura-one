# 個人レッスンの予約・日程調整（独立レビュー候補）

代表 2026-12-27 11:09「今はLINEのやりとりで個人レッスンをやる日と時間を決めている／わかりやすくやれない？」、11:10「モコはその機能をいますぐつけよう」。β249基点。正式版の必須完成条件には加えず、#118とは別ブランチで開発。実DB、通常公開サイト、本番、メール・通知、月謝・決済・練習出欠に影響させない。

## 使い方
- 予定の日付→個人レッスン登録→対象選手1名、時間・場所・内容/備考。最大8候補。コーチは直接1件確定することも可能。
- 選手またはその選手に現在紐付く保護者の希望日時回答→コーチ確認・確定。確定だけを月間カレンダーに緑の「個別」マークで表示。日別詳細と今月の調整一覧、選択日時・確定待ち・取消の区分。コーチは変更/候補再提示/取消。拠点フィルターとは別の個人レッスン（デフォルトの拠点選択でも見える）。
- 既存の team_events/athlete_schedule_entries を使わない。登録/出欠/月謝/既存私的日誌や個人予定の共有権限を変更しない。候補未確定はカレンダーの確定予定に混ぜない。ワンタップの選択とコーチ確定。課金と外部通知なし。
- 通信で書込結果不明→同じIDの読取確認のみ。自動再送しない。既に表示した予約更新は revision を照合。対象切替、ログアウト、権限エラーでは旧本文を残さない。別月の登録は表示月を移動して確認。

## 権限・実環境の保護
- 稼働βの情報スキーマ・FK/PKだけを読取。athletes(team_id,id) UNIQUE、teams、team_members(team_id,user_id,role)、parent_links(team_id,athlete_id,parent_user_id)、auth.sessions(id,user_id,not_after) を確認。個人レコード・秘密情報は読まない。
- SQLは `drafts/private_lesson_booking_v1_review.sql` の新規独立private表、RLS有効、クライアント直接GRANTなし。public RPCはauthenticatedのみ実行、固定search_path、現在のAuth session、匿名JWT拒否、所属の現ロール、対象active、親リンクを毎回再確認。作成コーチ本人以外は操作不可。退会/休会の本人/親から遮断、作成コーチは残った自身の予約を取消可能。対象選手/チームが既存の正当な削除操作で本当に削除された場合に新規予約行だけcascadeし、既存削除処理を阻害しない。担当変更による予約の移管は未実装。
- 同時確定を共有トランザクションロックで直列化、コーチ（チーム横断）または対象選手の時間重複拒否。境界一致は許可。希望者の役割/紐付けが変わっていれば確定拒否し提示し直す。日時はタイムゾーン明示、表示JST。作成の安定UUIDとrevisionで複製/古い画面の上書きを防ぐ。
- 実DBでの有効化前に、現在の権限修正#116の適用前後fingerprintを照合、オーナーのPCバックアップ・復元、実際の権限/施行後の負試験、専用試験アカウント、資料保管・切り戻しを検証する。別承認なしに実DBに適用しない。RPC未接続ではUIを表示しない。バックアップ不可期間に無理に適用禁止。

## 再現
- `python scripts/prepare_private_lesson_candidate_v1.py <exact-beta249-dist>` は β249 source 728ac015... index SHA256 33fcd620... を確認し、候補のみ生成。配信禁止。アプリでのキャッシュ、既存認証、DBスキーマを変更しない。
- PG17の新規空クラスタ（127.0.0.1:55441）に合成fixtureで `PG_NODE_CLIENT=/path/to/pg node tests/private_lesson_booking_native_v1.cjs`。ローカルnative PG17.12で合格：coach/選手/保護者/兄弟別/無関係/匿名/失効session/親ロール変更・リンク解除/休会、RPC直接権限、二重確定同時実行、他コーチ同一選手、連続枠、取消、stale revision/ID再送、希望者失効後の確定拒否。実スキーマ完全replayではない。
- `tests/private_lesson_booking_browser_v1.py <candidate-dist>` はChromium/WPE WebKit、320px/125%で3role候補提示→親希望→コーチ確定→選手/親の月間マーク、兄弟切替、ACK喪失確認、取消、ログアウト、未接続RPC非表示を確認。架空RESTであり生Auth・物理端末・配信は未確認。
- SQL、JS、HTMLパッチはレビュー候補。追加費用0円。
- candidate index SHA256 `4b9f276c5f1d019d9d0e32d843b319b84d3798806975ba8c7653473e7a4d9ae1`、module `080d0ed770f129b5dcc317324e5c8224c0d552058a670816687ec013114ca487`、review SQL `7958c1f9d0f55b67b513a4d28eefd32aba68596c4c56dc39eb9620e8a8edc1d4`。
