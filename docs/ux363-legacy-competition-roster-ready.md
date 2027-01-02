# UX363 — 大会・練習予定の登録前に出場選手一覧の確認を待つ

## 旧画面で実証した問題
コーチ「予定 → 大会・練習の出欠管理 → 大会・練習予定」（既存 eventForm47、月カレンダー経由とは別に残る登録フォーム）で架空大会名と開催日を入力。選手一覧のGETを保留したまま「予定を登録」を押すと、読み込み中の0人が意図した0人と区別されず、出場選手の登録なしに大会のPOSTが1回発生した。実DB・実選手・実通知は使用せず。実際の会員の誤登録を主張しない。

## 修正
- 一覧未確認の間は選手の選択箱を隠し、確認中であることをその場所に表示する。失敗時は「入力はそのまま」と明示し、44px以上の「出場選手を再取得」1タップで同じ既存読取のみ実行。
- 保存の入口でも、同じログイン・チームでの既存一覧取得成功を確認。未確認なら書込を開始せず、大会名・日付の入力を保持する。既存登録結果の確認導線を優先し、登録済み処理の再送はしない。
- 一覧取得成功後は旧来の複数選択と登録フローを維持する。取得結果が真に0件、または確認後に選手を未選択とした場合は、従来どおり大会だけ登録可能。練習・合宿の挙動や月カレンダー経由は変更なし。
- 320px/125% と 390px/200%で案内・再取得ボタンに読みやすい文字サイズ（19/30.4px）を適用、横はみ出しなし。390/200両engineの案内とボタンを目視した。

## テスト
```sh
python -I -B -O scripts/prepare_ux363_legacy_competition_roster_ready.py "$UX362_COPY"
unshare -Urn python tests/ux363_legacy_competition_roster_ready_browser.py "$UX362" --baseline
unshare -Urn python tests/ux363_legacy_competition_roster_ready_browser.py "$UX363"
unshare -Urn python tests/beta186_event_roster_browser.py "$UX363"
unshare -Urn python scripts/check_beta_auth_release_v1.py "$UX363" --chromium "$SAKURA_TEST_CHROMIUM"
```
全ブラウザ試験は Chromium/WebKit （WebKitは SAKURA_TEST_ENGINE=webkit）で実行、外部接続はOS隔離と全通信合成fixtureで遮断。旧では遅延中の大会POST1件・対象追加0件、新では遅延/503中に登録を押しても大会POST0/RPC0、名称・開催日保持。再取得1回でリスト確認、正規選手2名を選び、既存の大会POST1・登録RPC1で正確に2名。確認された空一覧では意図した未指定登録POST1を維持。ログアウト後の古い応答、選手・保護者に登録フォーム非表示を確認。β186のカレンダー・従来フォーム・複数選択・保存結果不明/同一ID再試行・家族閲覧も両engineで回帰確認。Python -Oでも基点不一致を拒否し入力不変。最終成果物の認証ゲート20/20合格、全試験OS隔離lo送受信0。
- 基点 UX362 index SHA256: `685a34c022d86c579008560ae6d1073d6637bd8caf3d1636d453557dca310da9`
- 最終 index SHA256: `da10e1fcffda6e70c259a4bad735af23bd4a4cdfb1e732c791c20732408434d5`
- 89ファイルの成果物: `b210593abdcb97041b885402f302f93721b16983ec3085ccbb5351397d327b09`
- #125 head 645004f8 の4外部チーム画面overlayに直接アンカー変更なし。実機・実DB・正式候補との意味上の統合は未検証。新規機能や完成条件の追加ではなく、独立PR #124の操作性修正。公開β314・本番・DB・他ブランチ変更なし。
