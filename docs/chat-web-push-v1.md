# チャット通知（β123と外部プッシュ候補）

本人 2026-12-24 15:53「チャットが来たらわかるように通知機能をつけたい」。

## β123公開済み（閉じているときの通知ではない）
- β122の未読APIを利用して、表示中だけ30秒ごとに確認。件数が増えたら上部に「新着チャットがあります」と出し、連絡を確認ボタンで連絡へ。初回表示は件数のみ。既読・通信障害・ログアウト・他アカウントの遅延レスポンスを処理。背景タブでポーリング停止、通信エラー時は60秒に戻す。未読データを端末に永続化しない。
- 選手全体の宛先人数は受信可能な紐付け済みアカウント数だと説明する。ログイン中かどうかは関係なし。送信資格と送信先変更なし。
- 実ベータの更新123確認。source 9142eb02e0e58674332ebb7f40af46af903e8563（前2673c53f83a955c2998183ec00192e1b75f58140）。index/sw/新chat module限定。旧ノート15画像・月謝・rank・連絡モジュールは以前のまま。通常公開/本番DB/βDB/費用変更なし。
- 架空 Chromium 320px（実際のiPhoneは未検証）で新着、繰り返し通知、非表示停止→再開、通信不明、ログアウト、高さ/幅と7送信scope、設定、既読、ACK喪失を確認した。実通知送信なし。
- 実βのアプリ内通知は新着未読の増加検知であるため、同数のまま別メッセージと置き換わる場合には新着バナーを保証しない。閉じた端末への配信は下記Pushで扱う。

## 外部Web Push候補（未稼働）
実βのメタデータ確認：notificationsはあるがpush_subscriptions/queue、notification_settings、pg_cron、pg_netなし（拡張は利用可能）。実Auth sessionsには id/user_id/not_after が存在する。他旧チャットや旧noticeの送信・通知を無断カットオーバーしない。

- `drafts/chat_push_devices_v1.sql`: private新規3テーブル、最初OFF。本人JWT session_idとauth.sessionsを照合し登録、個人ごと明示ON/OFF、同端末の読返しと再登録競合、登録前のチャットは対象外、全体/個別/拠点/同役割の送信時snapshot＋現在の対象・未読・取り下げ・退会/失効/セッション確認。worker専用claim/authorize/finish API。原則1分に1端末1件、1回10上限、rolling日500/月5000、3有効端末/本人・全登録10/本人・総1000レジストリ、サーバー失敗後に自動再送なし。404/410なら承認時と同じ登録revisionだけ停止。本文・氏名・team_idは端末通知payloadに含まれない。
- `drafts/chat-web-push-worker-v1.mjs`: pinned web-push 3.6.7の署名/暗号化リクエスト生成。正確なHTTPS allowlist (web.push.apple.com, fcm.googleapis.com, updates.push.services.mozilla.com)、URL正規化・認証情報/任意port/query/redirect拒否、送信前の再認可、1回POST、短いTTL、固定generic payload、provider bodyログなし。通信結果不明は勝手に再送しない。
- `drafts/chat-push-settings-v1.mjs`: 明示tapでのみNotification許可、同じOrigin/scope/SW登録を確認、端末登録・OFF、ACK喪失は読み取りで確認。サーバー未対応で勝手にOS許可を求めない。端末の秘密鍵は既存ブラウザ以外に永続化しない。
- `drafts/chat-push-service-worker-v1.js`: 通知に固定文だけを使い、クリック時に固定の同Origin連絡導線へ。β123のSWにはまだ入れていない。
- 架空DBとworker/Chromium検証済み。実Apple端末/実push配信/実DB/Edge/secret/cronは未接続。

## 次の接続手順（無料枠を維持）
1. 最新β123から進める。実catalogに照合する独立native schema・全コンポーネントのbefore/after一致／atomic RLS負テスト、同時登録/取消・読み取り・退出と古いチケット再利用・404/410の競合を追加検証。テーブル/RPCの権限は明示し、providerのendpointは別途検証。必要時に指数・10,000件規模で計画確認。rolling上限を破らない登録/チケットの保守を設計。
2. Supabase connectorには秘密への書き込み機能が未確認。秘密値をGit/チャット/コマンド出力/ブラウザに入れない。候補：Vault内にサーバー生成worker secretを保持し、サービス限定RPCで照合、VAPID鍵はEdge内生成・秘密鍵はVault/Edge secretのみに保持。公開鍵だけconfigに保存。実鍵の値を取得・表示しない。既存β用Edge JWT/新しいAPI key仕様を確認したうえで、worker自身の呼出元認証・認可を独立検証。公開関数の無認証濫用・リプレイ・制限/ログを検証してから有効化。
3. pg_cron/pg_netは実βに未インストール。Vault/cronジョブの権限・net queueの平文ヘッダーの閲覧権限（Supabase公式docs記載）を厳密照合し、必要な場合だけβに限定導入。1分の確認で未処理がある場合のみworkerを起動し、無料枠の上限に十分余裕を持つ。追加経費・有料プランなし。実ユーザーにテストメッセージを送らない。
4. Edge workerのWebPush暗号化ライブラリを固定、実Edge runtimeで互換性を検証。secret状態、API認証、空のqueue呼出（実送信なし）で確認。config初期OFFを保ち、実β画面・SW・opt-in/rollback確認後だけ有効化。候補の外部送信先は厳格なWebPush公式許可先だけ。
5. iPhoneのホーム画面PWAで本人が明示的に通知許可を選択する。Safariの通常タブでの背景配信を約束しない。βに反映したら本人へ正確な操作を案内。実機は本人の希望する実操作で確認し、まだ実機で動作未検証と伝える。

公式参考：
- https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/
- https://supabase.com/docs/guides/functions/schedule-functions
- https://supabase.com/docs/guides/functions/pricing
- https://supabase.com/docs/guides/platform/manage-your-usage/edge-function-invocations

## β124 / 2026-12-24 16:24 JST
- 本人の通知一覧改善要望に対応。共通の parent-inbox renderer で3役割をカード化。タイトル横の未読・既読バッジ、未読のピンク背景と左色帯、短い本文、日時・チームのメタ行、余白の削減。既読書き込み、ページング、失敗時再取得、権限、タブ・ログアウト処理は変更なし。実β124 (source be71f163a4749f6e52b88c188ee47ecc1bce6d23) 公開済み。320px/125%の架空3役割105件、未読フィルター、同時刻ページング、通信障害/他アカウント/退出/再ログイン、短い既読カード155px以下、バッジ横並び確認。実通知内容・DB・送信・費用変更なし。
- PRでの push 追加進捗：独立nativeの前208:377c570abe536272eaddf775bf0ef709（実βと一致）、後263:cf42f426b1c5ed34e7942a8bbbea02a8。新 provider fixture は auth.jwt の定義と auth.sessions の必要3列・読み取り権限。before/afterの意図的driftで完全rollback。実環境用の無効状態・匿名/失効session/サービスロールの否定sentinelを含む migration SHA fa1ec0bc1a3c71ff5cbca159389c7c75d3658d50062d8d7dfe71e995b34dc21c。承認カードの期限切れで実適用していない。実βのcatalog再確認必須。承認を迂回しない。実通知はまだ送られない。
- 架空PGliteで404/410の古い登録revisionによる新しい登録の誤失効を防止し、30日rolling上限のチケットを残した旧データのGCを検証。Deno Edge / worker秘密認証 / scheduling と UI/SW接続は次工程。UIの今回改善はこれらに依存しない。
