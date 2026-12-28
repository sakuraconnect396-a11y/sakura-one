# β299 コーチの個別コンディション推移の取得失敗
2026-12-28 JST／公開β298を基点。合同練習・個人予定メモ・正式統合変更なし。

## 再現
コーチ管理→選手カード→個別練習・記録→コンディション推移で、練習強度の取得が成功しても体調共有APIがHTTP503になれば、従来は失敗を空配列に置き換え、体調が「未入力」であるようにグラフを表示。架空データのみで再現。

## 改善
共有された体調の取得失敗と共有記録なしを区別。失敗時はグラフを表示せず、その場で再取得できる。日誌取得失敗も同じ再取得導線。期間を保持し、古いリクエストは既存選手・所属・画面・世代・セッションガードで拒否。共有済みの対象日誌・体調フィールドのみ描画。正常な空結果、既存のグラフ・日誌訂正・共有権限を維持。選手・保護者の既存画面は変更しない。

## 検証
- scripts/prepare_beta299_coach_condition_retry_v1.py：β298 index 33d1764b4ce6953baa7f671b9a2fc3e6b58316801c0f4be3716fc537eeb12ae3 のみ。候補 index c6f19955c520f26d37f9f6452e5afbedb45881197db5209db1a124265d2e8b66。
- tests/beta299_coach_condition_retry_browser.py：実UIの架空503再現、再取得成功、403、7/30/90日期間、別選手へ切替時の遅延破棄、ログアウト、権限外表示なし。320px125%・390px200% Chromium/WPE WebKit。既存管理日誌および育成記録回帰。
- 実機・実アカウント未検証、実DB・本番・通知・費用変更なし。架空合同練習デモ不変。
- 三役320px125%・390px200% Chromium/WPE合格。coach_diary_history_v1_browser.py、beta282_development_retry_browser.py Chrome回帰合格。
- 最終dist auth gate Chromium/WebKit 20/20、artifact f1a541a27f51f6fea485c6b06c54c95849222243a24ec1b587a7ecb9a7095ba3。
