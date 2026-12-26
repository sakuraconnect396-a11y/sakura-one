# 定例練習（出欠名簿未作成）の参加予定人数

- `coach_regular_practice_counts_v1(team, first_day)` は31日分のコーチ向け読み取り専用集計。拠点・その曜日を設定済みの在籍選手だけを対象とし、欠席連絡、休業日、同曜日の複数拠点（参加拠点の特定不能）を除外する。所属だけの選手、曜日未設定、休会・退会・卒業は参加予定にしない。名前や感想等は返さない。
- 既存の出欠名簿・振替・支払い・データ・RLSは変更しない。公開RPCは security invoker、非公開スキーマ内の集計は auth.uid と対象チームのコーチ権限を確認。匿名不可。APIのない環境では誤った0人や所属人数を表示しない。
- β v54にはオーナー承認の下、この集計だけを追加済み。通常公開版・本番DBに適用していない。同じmigrationを再実行しないこと。βでは月謝のコース割当API不足は別の課題。
- テストは `tests/home_week_count_browser.py`（架空Auth／REST、320px・文字125%）と `scripts/verify_coach_regular_practice_counts_v1.mjs`（使い捨てPostgreSQL、親・匿名・他チーム・コーチ権限取消、曜日未設定、重複、欠席、休業）。後者は `@electric-sql/pglite@0.3.8` の隔離インストールと `PGLITE_MODULE` を指定して実行する。
- βの架空デモ `/demo-home-practice-roster-v1` で3名中曜日設定済み1名の「参加予定1名」、欠席時0名を検証できる。
