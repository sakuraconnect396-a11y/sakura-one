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

## β125候補 / 12月24日 17:26 JST
- 実β124 source be71f163 のまま。追加候補 `scripts/prepare_beta125_chat_push_v1.py` はβ124の既存3ファイルのSHAを照合し、連絡タブの「チャット通知の設定」とSWだけを更新。3役割の実β相当320px/125%架空ログインで、初期OFF、明示OS許可、ON、ACK喪失後の読返し、自動再登録なし、OFF、別タブ・ログアウト、SW通知クリックの正しい遷移を確認。SWは固定の新着通知のみ受理し同origin既存アプリにフォーカス、なければログイン後連絡。実機未検証、**まだ実公開しない**。候補 assets index SHA 17732e78b1a8bc3d4ec149b3648328a189b1b5a7386e735fc8a0140829e1e790、SW 91c923cfaa1724ff45964cc7fe9ee13f1b62ef55af3b5707103b57a4baed38b8、settings bf01eba95518b0d1826c44f0abff8e8e1c160b01505778d4fe92aa1168b87e44。
- 端末のstatus/OFFは必ずそのendpoint。nullで同sessionの全端末に作用しない。ログアウト時に直前の端末endpointをメモリから使用し、旧sessionでOFFを一度だけ試み、既存Authセッション終了・ブラウザ購読解除を維持。
- **実β Edge chat-push-v1 v1 デプロイ済み** ID 1b72bb4b-562d-4c4b-b1d4-5a044c01ee00 SHA f7e40f56c9afda638810a0db03e55a032e79591be71a1ed6a60f7f221d90a467、verify_jwt=true。実匿名401、公開anon JWT＋不正nonce401、ブラウザOrigin405、DB未接続の偽nonce503を実HTTP確認。実配信なし。Deno 2.5.6で固定web-push 3.6.7と17依存をnpm lock integrity一致で取得、Deno lock canonical registry、架空VAPID暗号化・probe・bootstrap・nonce再利用拒否・通信失敗のテスト合格。ECE_KEYLOGを設定した環境ではライブラリを読み込まない。
- 長期worker秘密をpg_netのヘッダに載せない設計へ変更。DB ownerのみ発行する32-byte乱数の90秒限り一度きりnonce、DBにsha256のみ保存、pg_net bodyにはこの短期nonceだけ、Authorizationには既存公開anon JWT（role/ref確認）、VaultにVAPID privateのみ生成・保存。Edge gatewayのJWTとservice-only consume RPCによる二段階検証。プローブは架空鍵/暗号化のみ、実送信なし。Bootstrapは明示operator設定、1日最大3回、既存鍵衝突/再生成防止。cronは1分間隔だが未処理がある時だけ起動、5000回/rolling30日、配送の既存日/月上限維持。課金なし。PGlite fixtureで失効・不正role・queue列SELECT権限・service JWT拒否、初期OFF/idle/重複/期限/consumed/鍵保存を検証。
- 新規beta限定の統合OFF migration (`drafts/chat_push_worker_guarded_beta_20261224.sql`)：既存実catalog 211:546fcc6347429bde325be4fca8a72d95 と独立native一致、後298:ec2f0329dd5389a7a3411b72f258a905、before/after drift rollback合格。新規pg_net 0.20.4・pg_cron 1.6.4は実未インストール／net,cron schema未存在を先に検証。既存アプリobject厳密guard、新規providerのschema/関数/table/columnのブラウザ・serviceアクセスを閉じる。実providerインストールはネイティブ模擬契約のみで、現物のextension ACL・実動作は実β適用後に確認が必要。create job / key / dispatch / actual opt-in は行わず初期OFFのまま。旧β124の単独devices migration候補は superseded、再実行なし。
- 残り: 統合OFF実適用→実catalog/negative role確認→正確な公開anon JWTのみサーバー設定（秘密値なし）→手動プローブ（nonce/crypto/空queue、送信なし）→Vault鍵のbootstrapを実Edge内で確認→β125 UI/SW公開とasset照合→cron固定job、未処理のみ、無料枠・実probe確認後だけ明示opt-inのreadyに切替。iPhoneはホーム画面から本人の通知許可が必要、実機pushは未確認。

## 17:37 JST：pg_netの権限互換性で停止、HTTP HEAD方式へ
- 統合OFF migration chat_push_worker_guarded_beta は実環境の provider after guard で停止、完全rollback。実DB確認 pushテーブル0/pg_net・cron拡張0/net・cron schema0、既存catalog 211:546fcc6347429bde325be4fca8a72d95 unchanged。実データ/通知なし。**旧pg_net候補は再実行禁止**。Supabase 2026-11-30告知 https://supabase.com/changelog/pg-net-revoke-sticks では旧プロジェクトのpg_net権限はsupabase_admin付与のためpostgresでrevokeが効かない場合があり、アップグレード/復元後に反映とのこと。今回の実guard失敗の具体的な権限項目は未確認だが、旧版0.20.4の安全性を弱めず回避する。DBアップグレード・有料変更なし。
- 代替は **新規http 1.6 と pg_cron 1.6.4**。長期鍵はVault内部、DBで生成した128-bit乱数＋時間窓/用途を含む128-bit HMAC tagの64文字短期nonce。DB発行側は書き込み/行ロックをせず、Edgeのservice-only takeが別トランザクションで検証・消費・使用量上限をアトミック確保（現在/前分のみ）。native PG17の別接続を使い発行側transactionを開いたまま消費できる・再利用不可を実測。HMAC/改ざん/期限/用途/初期OFF、鍵bootstrap、未処理以外のhttp呼出なしのPGlite合格。pg_netの平文待機キューなし。
- pgsql-http upstream v1.6.0 http.cはHEADのみリダイレクト追従しない。固定β Edge endpointでAuthorization public anon JWT＋X-Sakura-Worker-NonceのHEADのみrequest、TLS検証を明示し接続5秒/全体50秒、レスポンスはHTTP状態のみ。Edge v2 **e631515e4bfe8c6f56aacce1bd8e611e4e41e32af21f4b85b90ccf2c0783520b** deployed verify_jwt=true、実HEAD 401/401/405/503全body0 bytes、Deno実暗号化・HEAD一度きりテスト合格。実配信なし。
- 新しい統合OFF候補 `drafts/chat_push_http_guarded_beta_20261224.sql` SHA 2f1d48e5bc258ef6a506d477b116d1164d49bd00a675fce1b69e43dd6bc09f40、前211:546fcc6347429bde325be4fca8a72d95 実一致、後300:88fdb391226ccc5c40c17e632346f9c3 native一致・both drift rollbacks。新規http extension-owned関数だけrole ACLを撤回、他既存extensions権限変更なし。具体的なprovider mismatch理由をguardで返す。実http/cron extensionは未インストール。最終実βで新規providerが安全と確認できた時のみ初期OFFの登録下準備へ。ユーザーには別方式へ切替報告済み。接続には追加の実DB承認が必要な場合あり。実端末未検証。

## 17:57 JST：外部スケジューラ候補とβ125実公開
- 実β125 source 7f09e6a0a9a84d1936593e1e337886943ff5b8d4、deployment appgdep_6b2cdd8e20208191b250ea507e7fbed4 succeeded。受信可能アカウント数に加え、コーチの「選手全体」宛先確認時のみ在籍選手登録数・アカウント未連携数の情報を表示。既存権限下のid/team/status/user_idのみread、最大500人keyset、一覧失敗/他チーム/表示切替/不整合時は人数を断定しない。既存送信stamp・scope・宛先計算・チャット本文・既読処理は変更なし。架空4登録/2未連携/2受信、403/遅延/500超、全7scope、旧foreground/履歴回帰合格。本人報告済。実β index 464efc7d2d8f130f2ef600975d7768c4af44c480864b47390ac1759dc681d9f6、SW 86ff48debbfe7b91c5624a2409d042c3aa900681d9695ed15fe9520c051da1dd、foreground 1a6efbf89a0c2959c9dc3cd20b755f64beae594a60cd1905fb5704153bfea7d9、roster c868a141d04a1a549c923ee998dba3fce22b8deb9ce4bfaa3e8b156b67a44070。実公開・HTTP照合済。
- 旧pg_net/http両migrationは実provider grant guardでrollback、再実行禁止。Cloudflare Worker外部署名方式はpg_net/http/cronの新規DB拡張なし。新しい統合OFF候補 drafts/chat_push_external_guarded_beta_20261224.sql SHA 21a4571c9788079d4b57cbb10bd2642868d1af997636a40b2d39a4bf9c2c496a、実/native before211:546fcc6347429bde325be4fca8a72d95 一致、native after301:bc90198e6d65823aa5a857eb0fb109ee、before/after drift rollback合格。**未適用**。Cloudflare公開鍵revisionとP256署名、時刻-90/+15秒、単回nonce、idleでも1分monotonic marker、probe完了記録、bootstrap once、VAPID private Vaultのみ、未処理時だけdelivery、read/unlink/logout権限検証。PGlite/Deno架空実暗号化テスト合格。Cloudflare workerにSupabase service_roleを渡さない。
- 実β Edge chat-push-v1 v4 SHA 8fd3aa5735c126c9c00c984d4d8599fb46aef3fc0964435176e7f9a8a88ef7bd、verify_jwt true、実POST401/401/405/503（DB未接続のためfail closed）。外部署名ワーカー候補のentrypointのみで、旧HEAD方式を置換。実配信無し。
- cloudflare/chat-push-scheduler-v1 は初期 Cronなし/workers_dev=false/preview_urls=false、専用のWorker無料枠。provision-public-key.mjs は認証済Wranglerで明示flagを与えた時だけ新規P256 keyを生成しCLI stdinへprivateを渡す（値を出力/ファイル/Gitへ置かない）。既存key上書き禁止、結果不明時再生成しない、公開revisionとx/yのみ出力。架空secret操作テスト合格。公開JWT/revisionはローカルvars、probeモードのみでまず検証。既存Pagesや本番は変更しない。
- β125実公開の上に再基準化したpush UI/SW候補 scripts/prepare_beta126_chat_push_v1.py、index SHA 96eb2d03ab1a5556c0ea87456225e18b70da32ed9c7c396b8f730f58b6440dd3、SW 02b092611c359730592ce56f3b6fa1972454945228f2fa2dc2ae85df3a4531cd、settings bf01eba95518b0d1826c44f0abff8e8e1c160b01505778d4fe92aa1168b87e44。3役割320px125%架空ログイン・明示ON/OFF・ACK・遷移・ログアウトテスト合格。**β126未公開**、実接続の確認後のみ。
- Cloudflare公式Free Worker cron 10ms CPU、ネット待機は除外、1分で44,640回/月以下、Supabase free Edge 500k回/月との比較。実契約Free確認、無課金、実ユーザーへの試験通知なし。Cloudflareログインが必要と本人に確認し「今ログインする」を受領。認証完了まではDB migrationのカードを追加しない。Cloudflare専用worker実setup→公開signing keyのみDB登録、統合OFF migration一度→実catalog/role→signed probe/finished_at boolean確認→bootstrap vault key有無のみ→β126 UI/SW公開→明示ONできるように初期設定。既存アプリ内通知はそのまま。
