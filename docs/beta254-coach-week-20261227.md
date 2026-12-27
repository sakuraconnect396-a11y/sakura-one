# β254：コーチの選手別週間予定と通う曜日設定

2026-12-27 13:30 JST 代表「週一なのに週2になってる／こちらでも修正できるように」。

## 原因
- 現行β253の選手別コーチ画面では `familyWeek90` がコーチの場合に選手の曜日設定を取得せず、`regularSitesOnDayV1` の表示は所属拠点の練習日をそのまま表示していた。週1選手の参加曜日ではない。実βの `practice_week_090` は weekly が1ビットのみという CHECK 制約を持つ（メタデータのみで確認）。スクショだけから実選手の登録内容は断定しない。実選手情報は閲覧・変更していない。
- 現行 `practice_week_090` RLS は自分または紐付け保護者用 `can_manage_attendance` のみ。コーチの既存 `get_family_course_preference_for_coach_v1` はcourse, age_bandだけ。コーチへの曜日の取得・更新は専用APIが必要。

## β253を厳密基点としたUI
- コーチの「選手の表示」選択時、現在の通い方・曜日の確認/編集欄を設ける。確認できた選手の曜日だけ「通う日」と表示。全員表示・拠点カレンダーの定例練習は従来どおり。チーム共通の明示的予定、大会、個人予定、日誌実績、出欠履歴は従来のまま。現在の曜日で過去の実績を書き換えない。
- 専用RPCがない場合は編集ボタンを表示せず、既存のcoach course readだけで週1/フリーを確認（曜日は未確認と明示）。個人選択で拠点定例練習を本人参加予定とは表示しない。実βの権限変更・新規データの作成は行わない。
- RPC接続後は週1はラジオ1つ、フリーは複数（所属する有効拠点の曜日のみ）。安定revision/既存revision条件・保存結果読取、再送なし。対象変更や通信失敗と失効時は別の選手に旧表示/応答を持ち越さない。選手/保護者は既存本人の設定と権限を維持。
- `drafts/coach_practice_week_254_review.sql` は隔離審査用、専用GET/SAVE RPC、active coachの実所属/session/active athlete照合と直接権限非拡大。既存practice_week_090のcourse/days/revisionだけ書換候補（age_band保持、fee契約/支払/実績/出欠は変更なし）。新規行はage_band未設定。RLSは変えない。既存バックアップ・復元と別承認なしに実βへ適用しない。通常本番、実選手/実家庭の情報・実料金・通知・費用変更なし。
- Native PG17.12 isolated synthetic: coach read/write; 週1二日拒否、所属曜日外拒否、別team/parent/athlete/匿名/匿名JWT/別session/期限切れ/role失効/休会拒否、直接RLS、revision/競合/冪等、既存age_band・月謝不変、家族側canonical読取に合格。実schema全復元・物理端末・実ユーザー書込は未確認。
- Browser synthetic Chromium: 週1日曜→水曜、フリー日水、ロストACK読返しのみ、API未接続で入力なし、3role/daily detail保持確認。index SHA256 65326229fb6ba4c360ed56ff35c05f12699339fb9bd7c0eb8b22995d687ea9e7。
