# β304 成長レポートの集計月未選択時の誤表示
2026-12-28 JST／β303起点。コーチ・選手・保護者の共通画面。

## 再現と変更
架空の12月30.4kmを表示した状態で成長レポートの集計対象月をクリアすると、月は空欄なのに以前の12月のグラフが残る。三役すべてで再現。未選択時には旧集計・体調グラフを消し「集計対象月を選択してください。」と表示。空欄が入力イベントで観測された時も即時無効化し、既存の世代番号で遅延した健康項目の取得結果を拒否。月を選び直すと従来の集計、年度切替、比較グラフを再表示する。集計式・データ取得範囲・権限・既存表示・DB/APIは変更しない。

## 検証
- scripts/prepare_beta304_growth_empty_month_v1.py：正確なβ303 index 3f7bf9c85c24c51031952ecfe3b407f42637b0fdbcb1a766d004124f8fd14d44 から indexのみ変更。β304 index 6f6b6f71b9e41d87cd20f1f57f6ee950e35f9be83c47b0076e5ab0a652cdff8b、artifact 7be1f95d9dfcdfec7b29b0eda354301db3fc49b2bfbc8e5ed44e5af50401efec。
- tests/beta304_growth_empty_month_browser.py：基準版3役再現、修正版3役320px125%／390px200% Chromium/WPE両engine。空欄、年度切替、再選択、遅延応答、兄弟/選手切替、logout。架空データのみ。
- β275比較と0・未集計の区別をChromium（両幅）/WPE、β282育成再取得をChromiumで回帰検証。実機・実アカウント未検証。実DB・通常本番・費用変更なし。合同デモ/メモOFF維持。
- exact dist auth20/20合格（Chromium/WPE、6桁／8桁復旧・招待・確認）。index/artifactハッシュ一致。
