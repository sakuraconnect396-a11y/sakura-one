# βチャット通知：送信者の操作を起点にする追加費用0円候補

## 目的と方式
Cloudflareアカウントの再認証が成立しなかったため、既存のβ専用Supabaseだけで受信者がアプリを閉じている場合にもWeb Pushを試せる構成を用意した。旧 `pg_net` / `http` / `pg_cron` 拡張方式、既存Pages、実DB、通常公開版を変更しない。Cloudflare外部署名方式の実Edge v4は残すが、今回の候補と同時に起動しない。

- 既存チャットの送信RPC、宛先確定、履歴確認、既存の送信結果はそのまま。確定した送信、またはACK喪失からの送信履歴確認が成功した場合だけ、現在のセッションから別の通知起動APIを呼ぶ。チャット内容、宛先、端末鍵は送らず、チームID・確定済みメッセージIDだけ。通知失敗は送信済みの結果を変えない。ログアウト・セッション変更時は起動しない。
- 固定β Origin、JWTゲート、Auth `/auth/v1/user`、署名済みsession_id・DB既存セッション・現在の役割・正確な送信者と直近10分の確定済みメッセージを確認。service-onlyの新RPCで当該メッセージのみclaim/authorizeし、他チーム・他の送信者・既読・取り下げ・失効・未購読の通知は扱わない。端末ごと一回のticket、1分の間隔、全体500件/日・5000件/30日を既存方式と共有。送信者セッション・所属をclaimとauthorize双方で再確認する。provider 404/410の登録revision制御も共通。
- Edge Background Tasks (`EdgeRuntime.waitUntil`) で返信後も処理。メッセージ一回、最大50端末、45秒の新規バッチ起動予算、1回5件。月5000起動、送信者日100起動をDBで制限する。端末に出すのは汎用通知のみ（氏名、本文、チーム、IDを含めない）。秘密鍵はEdge内で生成し、Vault内のみ保管。初期OFFから、オーナー管理のbootstrapの許可と、実際のコーチセッションによる1回の準備操作後にも通知はOFFのまま。キー存在と負の権限を確認後にONへ。秘密値は出力しない。
- Supabase無料プランのEdge上限：2026-12-24 確認 [Runtime limits](https://supabase.com/docs/guides/functions/limits) 150秒wall clock、2秒CPU、256MB。 [Background tasks](https://supabase.com/docs/guides/functions/background-tasks)。既存無料組織であることを確認。呼出しは送信時のみ・定期cronなし。ただし異常トラフィックや他の機能の使用量も確認し、無料枠の保証として扱わない。

## 制限（重要）
この方式は外部の定期再処理を持たず、送信元ブラウザが通知起動前に切断した場合、実行中のEdgeが上限で停止した場合、50端末を超える場合等はプッシュが届かない可能性がある。通知の厳密な到達保証ではない。既存チャット・アプリ内未読は常に正本であり、次回起動時に表示される。古いクライアントやDB直接の書込みからは起動しない。失敗後に同じ通知を勝手に再送しない。課金、既存データ、デバイス、本番は変更しない。安定した外部schedulerを将来追加可能にするが一つだけ稼働する。

## 12/24 18:55 JST 検証・引き継ぎ
- `drafts/chat_push_sender_guarded_beta_20261224.sql` SHA-256 `2b0aed20fae3112e570956e15c92c0109600347978cdd9a47c866db053bb4c21`。実β read-only schema 211:546fcc6347429bde325be4fca8a72d95 と独立native PG17再現の事前catalog完全一致、native期待事後299:6713c1aaaba33986b0c2ed557f789aad。両方向drift injectionで完全rollback。候補は初期OFF、まだ実DBに未適用。旧候補は使わない。
- `SAKURA_PUSH_SENDER_FIXTURE=1 node tests/reflection-052/chat-push-devices.mjs`：架空ロール/送信者役割・セッション・配送直前・他チーム・他メッセージ・失効と読み取り、および鍵初期OFF合格。
- `node tests/reflection-052/chat-push-sender-edge.mjs`／Deno 2.5.6 (web-push@3.6.7)：実crypto、固定Origin、厳格JWT/Auth、返信generic、service-only、background mock、bootstrap一回合格。`node tests/reflection-052/chat-push-sender-trigger.mjs` と `SAKURA_TEST_CHROMIUM=/tmp/chromium node tests/reflection-052/chat-push-sender-browser.mjs`：320px架空coach送信・ACK確認後のみ起動、通知失敗しても送信を変えない、logout後停止合格。既存12CI成功確認（旧1dfd44b）。
- 実β専用 Edge `chat-push-sender-v1` **v1**, id `f85e6da9-227a-4cc4-94a9-ed2a4abf303b`, deployed SHA `698a9c3bf833919e5666ea1f2c8a510a23800122da5dde27e04c8c4ae05b4f81`, `verify_jwt=true`。実HTTP CORS preflight204、匿名401、公開anon JWT401、別Origin403。DBは変更していないため実ログイン・配信は未検証。実β125 site source `7f09e6a0a9a84d1936593e1e337886943ff5b8d4` のまま。実ユーザーへ送信なし。
- 次：fresh β125 exact sourceを取得し、既存β126通知設定/SW候補を活用。現在のβの `chat-scoped-live-v1.mjs` の4送信・ACK回復入口にoptional onConfirmedを安全に限定patchし、固定通知hookとコーチ準備導線を作る。初期OFFと対象3ロール・通信喪失の回帰実施。実βの新DB migration承認を一度にまとめ、事後catalog/RLS/負試験を確認。オーナー明示の初期鍵生成後に実βUIを配備、設定ON/端末の明示通知許可を経て、本人物理iPhoneの受信は本人の選ぶ安全なテストで確認。実Auth/実機が未確認のうちは「プッシュ通知完成」とはしない。

### 12/24 19:12 JST 続き
- β125 exact source `7f09e6a0a9a84d1936593e1e337886943ff5b8d4` を取得し、`scripts/prepare_beta126_chat_push_sender_v1.py` で前β126 UI/SWに送信者起動を統合。既存foreground/rosterを保持。画面の更新番号126、index `bc3c143b2c0d80fcd783d669756d2b92c2943026d92966f5363b330725a58d64`、SW `02b092611c359730592ce56f3b6fa1972454945228f2fa2dc2ae85df3a4531cd`、foreground `b08891239856a6469e4614d6daa23279c465408c667a549fe2148040fa9c6957`。まだ実公開していない。
- 現在のセッションの当該teamロールを再確認する `chat_push_sender_state_v1(uuid)` を追加し、利用可能な状態のみ確定送信後のwakeを許可。コーチのみ初回準備ボタン、受付不明なら読み取りで確認（自動再実行しない）、選手/保護者には管理ボタンなし。`chat-push-sender-setup-v1.mjs`、`chat-push-sender-trigger-v1.mjs`。SDKの設定/権限は初期OFF。
- 新統合SQL `drafts/chat_push_sender_guarded_beta_20261224.sql` SHA `e62cc7038794281058b130f5ae1ae8dfa15129f09e9785094dd6a28eecbc82f4`。旧sender候補はsuperseded。実β before211:546fcc6347429bde325be4fca8a72d95 とnative一致、native after300:369654c40c93ff07f492035319041578、両drift rollback合格。追加stateの匿名・別team・別session拒否、初期OFF/準備/進行/準備済/readyをPGlite確認。
- 架空3役割 exact候補でcoach準備のACK喪失→読取確認（一回だけ）、選手/親の準備ボタン非表示、送信ACK喪失・個別返信再試行・グループ返信の確定後だけ3件wake、provider失敗してもチャット送信成功、以前の宛先/未読/権限/ページング/タイマー/失効/ログアウト回帰合格（タイマー初回のみ待機失敗、同候補を再実行して合格）。別OS権限/登録/OFF/通信喪失/通知タップ/ログアウト3役割320px125%全合格。旧CI 710cbf5 11/12成功、Diary real Auth browserは後段競技記録の選手ラベル選択で待機タイムアウト（前の実認証カレンダー・日誌・競技・出欠等はpass、今回の通知検証の範囲外）。次CIで確認し、テストは弱めない。
