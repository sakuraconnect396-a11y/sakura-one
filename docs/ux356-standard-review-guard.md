# UX356 — 大会標準記録の出場条件確認を連打しない

独立UXレビューのみ。正式版候補 #120 から UX315–355 を再現した後に適用する。公開β314、本番、DB/RLS、Codex #125 は変更しない。

## 再現と対策
コーチの「地域・カテゴリー等の条件を確認済みにする」を通信結果が返る前に2回クリックすると、同一の team/athlete/standard POST が2件送信された。既存のSQLドラフトには unique(standard_id,athlete_id) があるため、DB内に重複レコードができるという主張ではない。不要な通信と、結果の確認なしに繰り返す操作を防ぐ。

- 同じログイン・所属・選手・標準記録だけ処理中または結果未確認にする。実ボタン disabled に加えクリック側で拒否。
- 折畳み再開、同じ選手に戻る、処理中の再取得でも二重要求不可。他の許可された選手は独立。
- 結果不明時はカード内に「最新状態を確認」。既存の育成再取得を明示操作で呼ぶ。応答後に開始して成功した読み取りのみロック解除。サーバーの実際の確認済み/未確認を表示。自動再送なし。成功時は既存の再取得を保つ。
- logoutで消去。旧画面の切断済みボタンや旧セッションの応答で状態変更しない。選手、保護者は既存の閲覧のみ。サーバーの認可・冪等性・複数端末の競合、新しいAPIや永続状態は変更・保証しない。

## 検証
架空APIの全ルート横取り、service workers block、OS network namespace（loのみ、送受信0）。320px/125%、390px/200%、ChromiumとWebKit、コーチ/選手/保護者。
- UX355で同一POST 2件、UX356で1件。DELETE連打も1件。通信保留中の再取得・折畳・選手切替、503（実際には処理済み／未処理）、明示的な状態確認、再操作、切断済みボタン、logout。家族は書込0。
- 旧/新各6条件×2エンジン。UX327標準記録UI回帰は最終候補で各6条件×2。UX332目標登録回帰は途中候補（最終差分は標準記録の確認ボタン追加のみ）で各6条件×2。最終候補の認証ゲート20/20合格（Chromium/WebKit）。
- 390px/200% 両エンジンで案内30.4px、操作ボタン44px、横超過0、画像目視。正常時は確認ボタンと案内非表示。既存入力・表示・権限は維持。
- 既存の標準記録追加、確認・取消、履歴、3役閲覧・sibling、403/503読取、期限と再取得の回帰。

## 固定成果
入力 index SHA256 `990156d482429aa21b2ae04b56382804529e65ff994cc8fb1e9eade7f1688a04`。Python -Oでも想定外基点を拒否。

```sh
python -O scripts/prepare_ux356_standard_review_guard.py "$DIST"
python tests/ux356_standard_review_guard_browser.py "$DIST"
SAKURA_TEST_ENGINE=webkit python tests/ux356_standard_review_guard_browser.py "$DIST"
```

出力 index `8536a25b98b343da1ab0296643f05c242b61cc239d1162de0c84ed2021a54c4d`。
89ファイルレビューartifact `3f332db381d57b53fe63bfb314b558840b05d5f4233f3ef93089200d11363875`。
公開配信に必要な全資産を含む完全バンドルではない。認証試験は架空環境、実メール・実端末は別。

統合注意：#125 6fdbf38 で4つの外部チーム画面overlayを確認。標準記録の直接アンカーはなし。既知の共通 reset() 統合箇所では goalPendingUx332.clear() と新 standardReviewPendingUx356.clear()、Codexの招待非表示・closeCoachInviteJoin315()/resetScopedCoach315() を全て維持。権限上の意味的統合は別途検証する。#125への適用・merge・deployなし。
