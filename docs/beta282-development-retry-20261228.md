# β282：育成・健康情報の再取得

## 現象
β281実配布ソース（6baf216e170ae7bc15e2327c38f49ca0bd2f5f7d、index SHA256 e25f1b7e33ace8fa58629d00bc7f5b953b585429585c2967944c80e59beb41dd）を隔離ブラウザで試験。育成記録の取得中に架空503が1件発生すると「育成記録を取得できませんでした」「健康情報を取得できませんでした」のまま。同じ選手のまま再取得する操作がなく、一旦画面を閉じる等の操作が必要だった。コーチ・選手・保護者で再現。

## 修正
- 目標・大会/育成・大会に「育成記録を再取得」、怪我・体調に「健康情報を再取得」。両画面の実際の表示に合わせ、明示タップで同じ選手/チームの既存読み取り処理のみ再実行。
- 表示更新のたびに世代を割り当て、以前の読み取り結果・画面子要素からの遅延更新を遮断。切替・ログアウト・保護者紐付け世代の既存判定も維持。初期・更新取得中/失敗時には前回生成カードを撤去、独立の自己ベスト概要も該当表示の読み取り中または失敗状態にする。
- データの取得範囲、既存計算、怪我/健康の同意、書込・RLS・API・権限は変更なし。自動再送・保存・実DB操作なし。

## 確認済み
- 架空3役割、320px125%・390px200%、Chromium/WPE WebKit：初回503、再取得、403失敗で旧カード消去、怪我・体調側から再取得、既存目標・権限、兄弟/選手切替およびログアウト後に遅延到着した結果を表示しない、書込0、横スクロールなし。
- β200両engine（親の子ども選択/権限・休会・一人）、β146/149/274 Chromium（目標登録/標準/怪我の絞込・日付・申請、過去目標、三画面）。実ユーザー・実端末は未検証。
- exact β282 index SHA256 b791d37dabacec47b7d555d30f7d7f6b3a8316007583cecd6cef28273f617262。標準認証ゲート Chromium・WPE WebKit 20/20 合格、artifact SHA256 59b7ca1ff3ab3e1ae7e604db5302e02c8cfb138836da8216a4ad890bc409fd7b。β275成長比較も両engine三役で合格。

## 再現
```sh
python scripts/prepare_beta282_development_retry_v1.py /tmp/beta282
SAKURA_TEST_CHROMIUM=/tmp/chromium python tests/beta282_development_retry_browser.py /tmp/beta282
SAKURA_TEST_ENGINE=webkit python tests/beta282_development_retry_browser.py /tmp/beta282
python scripts/check_beta_auth_release_v1.py /tmp/beta282 --chromium /tmp/chromium
```
