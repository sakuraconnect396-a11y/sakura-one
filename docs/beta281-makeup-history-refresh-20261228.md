# β281 選手・保護者の振替履歴の更新導線

## 現象
実β280配布成果物（Site source e7f4e5bd5234e737ca3af55f3ceea51e77917179、index SHA256 d171cc1bd5d9683c11af2349a6c450d9dbfb6bcaaa9ddcc91462362bbf5b4fd7）を架空データで検証。履歴53件で初期50件表示時、更新ボタンは最初の履歴カードから10,367px下にあった（選手・保護者、320px・文字125%）。最新の承認状態を確認するだけでも長いスクロールが必要。

## 変更
- 選手・保護者の振替申請履歴タイトル直下に「申請履歴を更新」を移動。元のボタンは削除し二重に表示しない。
- 表示は最新10件から開始し「10 / 53件を表示」など全件数と表示数を明記。既存の50件追加ボタンで全履歴を表示し、状態別件数・旧カードの詳細・既存の降順を維持。
- 同じスコープの明示更新、通信失敗後の再取得は表示上限・絞込・選択を保つ。絞込変更は10件に戻す。アクセス拒否、別の兄弟・チーム・ログアウトでは既存の状態破棄に従う。
- 候補抽出、申請、結果確認、二重送信防止、承認、予定/実出席、API/RLSは変更なし。コーチの管理・件数・検索は変更なし。実DBへの接続・書込、実アカウント、通知、本番、個人予定メモ有効化なし。

## 合格済み
- 新規 fixture 53→54件、表示10件→追加全件、更新・503再取得、絞込、空、兄弟切替、ログアウト、申請送信0、幅320px125%/390px200% Chromium/WPE WebKit。更新は最初のカードより204/224px上。
- β208 選手/親の選択維持・再取得・既存申請確認・二重送信防止 Chromium/WPE WebKit。
- β135 選手・親・コーチの既存出欠絞込/振替管理、makeup_history_v1 選手/親の通信障害・否認・読戻し・デモ Chromium。
- 実端末、実権限/実DB利用は未検証。標準の20回帰認証ゲート Chromium + WPE WebKit 20/20 合格。index SHA256 e25f1b7e33ace8fa58629d00bc7f5b953b585429585c2967944c80e59beb41dd、artifact SHA256 8612f0e38585943f92d73d3ab29c7d767049277622a0fcb79464a4162a751c97。

## 再現
```sh
python scripts/prepare_beta281_makeup_history_refresh_v1.py /tmp/beta281
SAKURA_TEST_CHROMIUM=/tmp/chromium python tests/beta281_makeup_history_refresh_browser.py /tmp/beta281
SAKURA_TEST_ENGINE=webkit python tests/beta281_makeup_history_refresh_browser.py /tmp/beta281
python scripts/check_beta_auth_release_v1.py /tmp/beta281 --chromium /tmp/chromium
```
