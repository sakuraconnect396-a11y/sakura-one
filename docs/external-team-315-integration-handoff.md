# SAKURA ONE Ver.1.0 外部チーム導入・統合引き継ぎ

2026-12-30 20:59 JST。オーナー最新指示: 正式版完成を最優先、外部チーム導入・複数コーチ/拠点・15名3コーチの安全な運用を仕上げる。既存機能の改善と新機能を分け、次期版の機能は別ブランチ。正式版の完成条件をむやみに増やさない。本番・公開β・実データは変更/削除しない。追加費用0円。詳細履歴は [external-team-315-onboarding.md](external-team-315-onboarding.md)。

## 統合の基点と担当
- 正式候補 [#120](https://github.com/sakuraconnect396-a11y/sakura-one/pull/120) e0a61d04e8485e979f1afd90357f71c33376661b。Codex: 正式統合、認証、権限、復元、回帰、リリース判定。
- モコの外部導入 [#121](https://github.com/sakuraconnect396-a11y/sakura-one/pull/121) ベースは #120、検証済みコード基点 9829319591011d3b1098453abc0a59f768291894（この資料追加以後は最新headを確認）。未マージdraft。
- チャッピーの [#122](https://github.com/sakuraconnect396-a11y/sakura-one/pull/122) a11c48c4685dfc17158697f06fe82139824c962c は offline.html / team-notes-283.js と依存資産検査。正式配信物への統合時に保持。公開β314は維持。
- 既存の選手・保護者・コーチ権限、データ、登録曜日と原則参加、親限定月謝、本人共有時のみ親の日誌、既存ブランドを維持。限定コーチに legacy coach membership を付けて UI だけで絞らない。

## 検証済み（架空・隔離のみ）
|運用|確認|
|---|---|
|チーム発行・招待|確認済み初代代表のoperator発行、別メールの追加コーチ2人、選手15名、親14アカウント15リンク。代表は全拠点、各担当は複数拠点を選択・変更・解除、別チーム遮断。|
|予定・練習|東8名/西7名の週1原則参加、通常未回答なし、担当出欠訂正履歴、対象メニュー、欠席/振替承認後の受入guestと元欠席維持、大会の回答制。|
|既存機能|100/200/400mの小数3桁と風・承認・ランキング、15日誌と同意、別コース月謝15件・同一receiptと兄弟別支払い、親以外の金額拒否、親/選手/共通ノートと親14名向け連絡、担当解除後記録保全。|
|再現|PGlite 12 suite（subsetおよび#120の72 SQL・62 public表を再利用したarchive）、前head CI10/10。既存の追加コーチ画面でChromiumとWebKit両幅・5role、Auth gate20/20。最新CIは最新headで確認する。|
|未確認|現行実Supabaseの全定義・実Authメール・Vault/Storageを含む完全復元、実iPhone、配信資産、閉端末通知、実際の15世帯の運用。|

## 外部導入の残課題を限定する
1. 既存振替の承認後に雨天で練習中止できない問題を解決。取消と否認を混同せず、原承認・実績・元欠席・対象通知を保持。両pilotで現在の安全な拒否を再現。安易な削除・全公開・付与拡張は禁止。
2. 既存機能の担当範囲を仕上げる。限定コーチは現状、担当名簿・予定・出欠・練習メニューまで。担当選手の日誌/競技記録に必要最小の閲覧・指導権限を明示し、健康・月謝・他拠点・本人同意を保護。管理者は全拠点。明示的な新機能は次期版に分ける。
3. 初代管理者の本人確認・登録→operator発行、既に限定コーチの別チーム招待受諾、必要な付与解除と再任（過去権限・receiptを復活させない）。実環境の初回メール送信枠・到達は別承認の上で段階検証。新しい大規模チーム向け機能・決済・GPS・外部連携等をv1.0条件に追加しない。

## Codexの統合手順（実行先は隔離のみ）
1. 最新3PR、base/head/差分・依存資産を照合。古いindexで別作業を上書きしない。#122の資産補完を維持。実β314のindex SHA256 68f156fcb4ecf8f32ad50d8a5b74f4b6b6ee6a4248fa33106be4e8451223b296、#120 stage index 9384d904afd42ffa4e414bea8985ae7797e7e10f1f48df1d8082e90a60883b1d。過去のhashは最新版が変われば再照合する。
2. 隔離のDB再現では `tests/reflection-052/external-team-pilot-archive-315.mjs` の順序・前提・guardを使用。provision → coaches → location_coaches → scope_entry → scoped_schedule → scoped_write → scope_change → coach_invites → scoped_event → scoped_menu → scoped_makeup → scoped_event_edit。これは正式移行順ではなく、既存#120 archiveと実βの定義差異（roster欠落、makeup3関数）を同梱review fixtureで補う隔離再現順。実データ用の移行を生成する前に対象の完全なcatalog/ACL/RLSを比較し、既存の適用済migrationを再実行しない。guardが拒否したら原因を調査し、digestを改ざんしない。
3. UIレビューoverlay順: `prepare_external_manager_315.py` → `prepare_scoped_coach_315.py` → `prepare_scoped_makeup_315.py` → `prepare_coach_invites_315.py`。各々exact入力を照合。最新正式候補と独立した出力へ適用し、同梱mjs/css、manifest、SW、offline/ノート資産を完全照合。候補を公開ビルドへ組み込む時は別レビュー・明示承認。
4. ローカルのみ:
   - `npm ci --ignore-scripts --no-audit --no-fund --prefix tests/reflection-052`
   - `npm run test:external-teams --prefix tests/reflection-052`（12 suiteを再確認）
   - disposable PG16/PG17で `bash tests/external_team_315.sh`、`bash tests/external_team_scoped_write_315.sh`、`bash tests/external_team_scoped_event_315.sh`。本番DSN禁止。
   - 2幅・全roleで `tests/external_manager_315_browser.py`、`external_scoped_coach_315_browser.py`、`external_scoped_makeup_315_browser.py`、`external_scoped_practice_edit_315_browser.py`、`external_coach_invite_315_browser.py`、`scripts/check_beta_auth_release_v1.py` をexact完成物に対してChromium/WebKitで逐次。#120既存回帰も保持。
5. [v1-migration-314.md](v1-migration-314.md) と [calendar-314-preflight.md](calendar-314-preflight.md) の既存完全復元、秘密/実通知遮断、他team/失効/negative、同一データの全体fingerprint、rollbackを統合状態で確認。既存暗号バックアップを使い、本人に重複export依頼しない。実端末確認後も別の明示承認までは公開しない。

## 類似アプリを参考にした継続ブラッシュアップ（2026-12-30）
参考画面は公開の公式説明/操作資料で観察し、素材・ロゴ・配色・UIはコピーしない。既存SAKURA ONEから良くなる具体的な変更だけを採用する。

- [TeamHub公式イベント操作ガイド](https://tips.tmhub.jp/posts/event_function/) の画面では、ホーム上部に近い予定と作成入口、イベント詳細に日時・場所・回答がまとめてある。SAKURA ONEでは予定を最上部に、重複した練習ラベルを削減、日時・拠点・対象を一画面で確認できるかを比較する。定例の毎回回答は採用せず、欠席/振替だけ。大会・合宿は回答制。
- [Sgrum公開出欠操作マニュアル](https://image.sgrum.com/s1136ghtte/view/hp/0001/0002/0031/20250602110808_274.pdf#page=3) の月間予定は対象範囲の色・凡例、回答一覧は未回答/回答済を分け、対象となる子供も明記。SAKURA ONEは拠点名と短い予定名を色だけに頼らず表示、兄弟切替を常に明示。未回答は回答が必要な大会等だけ、赤い未読は閲覧済みの確認後に消し、未設定とは区別する。
- [スポスル公式機能紹介](https://app.sposuru.com/apps/lp-publish2) の出欠管理画面は管理者向け絞り込み・出欠状態の一覧、予定の繰り返し、掲示板での中止/変更共有が参考。SAKURA ONEでは既存の拠点別・出欠・振替待ちを対象と同じ画面から確認、操作を増やさず雨天中止の受け手に迷いがないことを測る。広告や有料決済は取り込まない。
- 既存ユーザー報告・レビューも照合し、スマホ320px125%/390px200%、スクロール量・タップ数・読める文字・対象/時刻/拠点の間違い・再送/通信失敗・既読の整合性を改善前後で比較する。コーチ/選手/親の共通問題は3画面確認。類似アプリを追うこと自体を正式完成条件にしない。後続の追加機能や新規事業向け拡張は次期ブランチで扱う。
