# β269 長いチャット連絡を一覧で確認しやすくする

本人の正式版最終指示（既存機能の完成度、スマホでの視認性、重複の整理、三画面共通）に沿った表示のみの修正。実β268のindex SHA256 `18e14ed78fe9223571ee1654cf471b163d02e5dbaa270d0aeba48ba3f4516de3`／chat-scoped-foreground-211.mjs SHA256 `1c84d9b128e7e3930a8656ac0e82f04a3152e25af3a08dd0278ef0b0eeb7cc68` を検証して再生成。

## 再現と改善
- 390pxの架空保護者・選手・コーチの長文チャットを実β268で再現。保護者/選手の長文1件が696px、コーチ636pxあり、他の連絡や通知までスクロールが必要。短文は従来どおり全文。
- 3行または100文字を超える本文だけ、最初の3行・最大100 Unicodeコードポイントの抜粋と「本文を読む」を表示する。タップで元の全文を表示し、抜粋は非表示にするので二重に読まなくてよい。全文の改行は保持。本文開閉は既読にしない。明示的な既読・返信・未送信下書きはそのまま、別チーム・ログアウト時の既存スコープを維持。照合済み行の表示箇所に限定し旧moduleは保持する。
- 390px通常字の同一架空メッセージ、保護者/選手374px（−46%）、コーチ314px（−51%）。既存の通知、チャット通知設定、ノートや投票へのスクロール量を削減。390px/200%・320px/125%も横はみ出しなし。ブランドピンク、ネイティブdetailsと44px以上のタップ面を保持。
- API・読み書き範囲・権限・受領確認・履歴・送信処理・既読処理を変更しない。実DB・実利用者・実通知・通常本番・費用変更なし。Codex #118の出欠内部と個人予定対象指定から独立。実iPhoneや実アカウントは未検証。

## 検証と再現
```sh
python scripts/prepare_beta269_chat_long_message_v1.py <exact-beta268-dist-copy>
SAKURA_TEST_ENGINE=chromium python tests/beta269_chat_long_message_browser.py <dist>
SAKURA_TEST_ENGINE=webkit python tests/beta269_chat_long_message_browser.py <dist>
SAKURA_LARGE=1 SAKURA_TEST_ENGINE=webkit python tests/beta269_chat_long_message_browser.py <dist>
python scripts/check_beta_auth_release_v1.py <dist> --chromium "$SAKURA_TEST_CHROMIUM"
```
全HTTPは架空fixtureで置換。長短のメッセージ、展開、全文の原文一致、開閉だけで既読にならない、明示的既読、開閉で返信下書きを失わない、タブ移動後復元、ログアウトの画面消去を両エンジン3役割で確認。通常390px前後を画像比較。320px125%/390px200% Chromium・WPE WebKit合格。

index `7ea59357d543f62ba60b6342ffa5a61d1dac856a2e3f3c4b310d8be3255db573`、module `6ba8d9fb049f4d2cfa41464e2703fe2686d0f37c18980963f030caa7347ec8c4`、artifact `929b6519eed86dc3877d6a70b7ba5c9b4467e9d26d51a81270f8eb0c19e20b24`。

既存β206返信下書き（権限変更・ページング・応答遅延）、β207送信下書き（宛先再確認・応答消失・重複防止）、β211チーム間未読導線、β212通知範囲、β237通知展開はChromiumとWPE WebKitで回帰合格。β171受信/送信と既読・未読、およびβ156連絡・記録・全タブの役割境界はChromium合格。
exact release gate Chromium/WebKit 各10、計20合格（最終成果物一致）。
