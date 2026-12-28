# β283 投票の回答締切を日本時間で正確に表示

## 現象
実β282配布物（Site source 987c3130ddf6aa7ca1e6bba6d649c83d29bc9186、index SHA256 b791d37dabacec47b7d555d30f7d7f6b3a8316007583cecd6cef28273f617262）を架空データで確認。投票の締切が日本時間午前9時の場合でも日付しか表示されず、当日中に回答できるように見える。さらに日付ちょうどより1マイクロ秒後の締切は従来の「1ms前」表示で前日となる。3役割で再現。

## 修正
- 現在のサーバー返却deadlineから日本時間の表示を生成。午前0時ちょうどの排他的な締切は「前日中」、その他の時刻は日付＋24時間時刻（必要時だけ秒・小数秒）。端末タイムゾーンによらず同じ値を表示。
- 投票カードの表示文言のみ。コーチの当日中指定・掲載、サーバーの締切判定、手動締切、匿名結果・回答処理、ドロップダウン、下書き、通信失敗後の再送防止、読取範囲・API・RLSはそのまま。
- 新モジュール team-notes-283.js は旧279から上記表示変更のみ。旧ファイルを維持。

## 確認
- 3役割、320px125% / 390px200%、Chromium/WPE WebKit、端末TZ Honolulu：JST午前0時・09:00・18:30・10:15:30・0時+1µs・年末、更新後同表示、締切済み回答不可、権限、横スクロールなし、実書込0、ログアウト。
- β172・221・238・279 Chromium、β205両engine：絞込・下書き・既存回答/締切確認・通信不明・ノートの開閉・権限。
- index SHA256 79def4a39a95f15ba4f7e4bc2bc76f9bd7165e347dc921f13a638235074eeff1、module SHA256 76ef3abd455403fcc3b43deb82f94af1846dd7fedbc433aba0ed6e68a1cd288b。標準認証ゲート Chromium・WPE WebKit 20/20 合格、artifact SHA256 f30edb67dcddc7f56b0278eea4b3d4430908d53d0533792bbc6cc81098a5b4e8。既存parent_polls_beta89 Chromium 選手・親・コーチの投票・掲載・締切・既存デモも合格。実機・実利用者は未検証。本番/実DB/通知/追加費用なし。

## 再現
```sh
python scripts/prepare_beta283_poll_deadline_v1.py /tmp/beta283
SAKURA_TEST_CHROMIUM=/tmp/chromium python tests/beta283_poll_deadline_browser.py /tmp/beta283
SAKURA_TEST_ENGINE=webkit python tests/beta283_poll_deadline_browser.py /tmp/beta283
python scripts/check_beta_auth_release_v1.py /tmp/beta283 --chromium /tmp/chromium
```
