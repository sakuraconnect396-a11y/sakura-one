# ノート画像：Supabase接続候補（12/24 08:45回）

公開β106は維持（画面変更なし）。画像添付の実Supabase接続を想定した**サーバー側コード候補**を実装。実プロジェクトのAPIキー・DB・Storage・実利用者には接続していない。公開サイト・料金変更なし。

## 仕様
- `drafts/note-image-supabase-handler-v1.mjs` は明示的な enabled/verifiedCatalog/verifiedStorageContract 承認、固定origin、信頼済みpool/codec/rate limiterが揃う場合にのみ組めるサーバー構成。環境変数やsecretを勝手に取得せず、listener起動や公開を行わない。
- `drafts/note-image-supabase-adapter-v1.mjs`: 固定HTTPS project origin、低権限APIキーとserver専用Storageキーを分離。新APIキーはapikey、レガシーservice_role JWTは認証ヘッダーも付与。ユーザーAuth bearerで /auth/v1/user を照合し、署名未検証のpayload・user_metadataを権限に使わない。Authが成功した同じJWTのsub/iss/aud/role/exp/session_idを確認、専用SQLでauth.sessionsのid/user_idを照合。サインアウト失効のテストは架空の削除で行う。
- 各一覧/個別ダウンロードはユーザー自身のREST/RLSで対象ノートが非archived・同チーム・同IDであることを前後確認、ready画像の列権限のみ、scope/件数/byte_size照合。ノートが見られない場合は空一覧と区別。Storageキーはこれらのread/認証に決して送らない。
- private SQLは固定の8クエリだけ、parameterized。専用NOLOGIN role `sakura_note_image_worker_v1` はprivate関数の必要署名のみ（maintenanceやテーブル直接SELECT/書込なし）。trusted poolの同一transaction/connectionでcurrent_userを確認してから実行、異なる役割なら実行せずrollback、再試行なし。接続role/loginの構成は所有者が確認。既存service_roleの必要な許可は保守用として維持する候補。
- Storage API は固定private bucket、UUID生成パス限定、POSTのx-upsert:false。既存画像の更新/削除/署名URL機能なし。キャッシュ・redirect拒否、byte bound、upload後/認証GET前後に固定private metadata関数でstate/path/version/size/MIMEを確認。APIが版指定GETを保証するとは主張しない。代わりに保存したJPEGのSHA-256をユーザー非公開列に保存し、upload直後のreadbackとdownload時の実バイトの一致を必須化。version/byte hash/容量/公開先・Auth失効・版更新を検証。応答喪失・readback不一致で再PUT・再finalizeせずclaimed保留維持。
- SQL候補、新規 `private.note_image_storage_metadata_v1`、`private.note_image_session_active_v1`、finalizeのdigest引数、private objectのdigest返却、専用role。旧候補は未導入なので別の実DB移行を勝手に実行しない。読み取り専用 `scripts/check_beta_note_images_v1.sql` に構造/署名、auth.sessionsとstorage.objectsの必要列、digest列、worker role/権限/maintenance拒否の検査追加。実catalogの定義と既存ポリシーを確認してから適用する。

## 公式契約の根拠と未確定条件
- [Supabase Auth getUser](https://supabase.com/docs/reference/javascript/auth-getuser)：Auth serverにユーザー情報を問い合わせる。 [User sessions](https://supabase.com/docs/guides/auth/sessions)：サインアウト後のsession_idを確認。タイムアウト/実設定は実検証する。
- [API keys](https://supabase.com/docs/guides/getting-started/api-keys)、[Data API](https://supabase.com/docs/guides/api/creating-routes)、[Tables exposure change](https://supabase.com/changelog/45329-breaking-change-tables-not-exposed-to-data-and-graphql-api-automatically)：apikeyとユーザーBearer、明示列権限・RLSの確認。新secret keyをBearerとして送らない、legacy JWTを混同しない。
- [Storage standard uploads](https://supabase.com/docs/guides/storage/uploads/standard-uploads)、[Serving authenticated assets](https://supabase.com/docs/guides/storage/serving/downloads)、[Storage access control](https://supabase.com/docs/guides/storage/security/access-control)：非上書きupload、認証GET。Storage DB metadata/版の具体的実プロジェクト契約は未検証なので、catalog＋実Auth/Storageの検証前にenabledをtrueにしない。
- 実Storage/DB/RLS/Auth、実無料枠・帯域・プロジェクト/アルバム合算、外部サーバーホスト費用0円、rate limiter（匿名Authへの濫用対策も）、実機・PC復元・本番承認は残る。セッション/権限は複数回確認するがDB/HTTP間競合の原子的保証はしない。

## 検証（架空データ・隔離のみ）
- `tests/reflection-052/note-image-supabase-adapter.mjs`：HTTP→実JPEG codec→実候補adapter→mock Supabase transport/SQL。偽token/別issuer/audience・期限・セッション失効・匿名拒否、公開先、非上書き、Storageバイト/metadata改変・digest不一致・上限・redirect・応答喪失・誤DBロール・private固定SQL防御、full handler構成、secretはStorageだけ。
- `tests/reflection-052/note-image-supabase-integration.mjs`：**実PGlite候補RLS/private SQL/専用role** + mock Auth/REST/Storage transport。実JPEGを格納→親のみ閲覧、同じ長さの改変JPEG拒否、親リンク解除中の取得拒否、Auth session削除、公開先変更後は選手のみ、stale revisionの取り下げ拒否と正しい取り下げ、バイト/履歴維持。
- `note-images.mjs`: 既存quota/role/失効/期限切れ回帰、新digest/metadata/session関数・workerの直接読取/maintenance拒否・catalogゲート正負、意図した列権限/worker直接権限の付与を検知。 `note-image-service.mjs`・`note-image-http.mjs` 回帰も合格。
- 最新β106実ソースと隔離月謝＋ランキングのloopback login入口（架空Auth、実local HTTP、320px125%）再試験：画像追加2回・ACK喪失・再読込/blob破棄・strict/ready拒否、選手/親の読み取り、実外部通信なし。公開デモ/βは更新なし。
