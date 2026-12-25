# Album beta integration boundary

The isolated session adapter accepts an authenticated Supabase client and a trusted transport. It does not deploy an endpoint or apply SQL.

- Identity must be a stable session/scope token replaced on logout, account change, membership change or team switch. Dispose the mounted session synchronously on those events.
- Transport reserve, transfer, finalize, abort and remove must independently authenticate and authorize each operation. Never expose service-role keys or grant browser access to private SQL functions.
- Remove must return true only after the trusted worker confirms object removal and quota reconciliation. On ambiguous failure refresh state rather than retry blindly.
- Before beta activation: restore backup in isolation, verify schema and grants, connect the actual worker, test coach/athlete/parent/unrelated/anonymous and revoked access, test upload and deletion lifecycle, and verify actual mobile browsers.
- No production changes or paid resources are authorized by this draft.

## 2026-12-25 実β153の状況と接続前ゲート
- β153の公開HTMLのアルバム実装は旧試作 `drawAlbum18` / IndexedDB / localStorage（「写真・動画はこのブラウザ内だけに保存」）。認証後のクラウドアルバム導線・専用モジュール参照は見つからなかった。これはノートの15枚添付とは別機能。クラウドアルバムを利用可とは報告しない。
- リポジトリの `drafts/album-*.mjs` は隔離候補。今回UIの書込は明示権限＋必要な信頼済みtransportが揃う場合のみ。読取専用セッションはtransport不要。表示中のIDのみプレビュー/削除、保存ACKと再取得結果が一致しない・権限失効・通信断時は旧一覧/プレビューを消し、再取得成功まで操作不可。添付時は確認。ログアウト/チーム切替時は呼出側が同期disposeすること。UI判定はサーバー認可の代替ではない。
- 現候補は1ファイルずつ追加、100件上限の一覧。Specの複数追加・写真動画圧縮・容量表示・全件ページング・同意管理は別途必要。APIで実行時に内部写真/内部動画の同意、公開範囲、撮影対象の同意情報と撤回を正しく扱えること、退会/休会や保護者リンク解除時にアクセスを失うことを隔離環境で証明するまで実βへの接続は禁止。外部共有は別の明示同意なしに行わない。
- 現有の隔離SQLは主にルーム所属/ready/Storage/private/容量/オブジェクトライフサイクルの候補。同意の網羅的な強制や実Storageの認証・不可変性検証、削除フェンスと孤立オブジェクトの回収、サーバー側実デコーダー、無料枠実容量・通信量の確認はリリースゲート。実DBの現状は未検査であり、SQL再実行は禁止。本人のPCバックアップと復元検証が必要。
- ローカル60 unit全PASS。320px/125% Chromiumの隔離ブラウザで読取専用/選手/保護者/コーチ、権限撤回後の追加/削除拒否、架空追加1回、応答喪失の再送防止、再取得後表示、読取拒否時消去、ログアウトURL破棄PASS。GitHub CIは全album候補unitへ拡張。β153旧CI12/12成功。実DB・実画像・実Storage・通常本番・実βサイト・費用変更なし。

## 12/25 07:00 以降：複数撮影対象・内部同意の隔離候補 v2
本人06:57「やろう！次はなにやる？」にアルバムの安全化を案内。β155のクラウドアルバムはまだ未接続（実βbucketはノート専用1つだけ）。今回は **候補SQLと架空試験のみ**。実βへ適用しない。

- `drafts/beta_album_subject_consent_v2.sql` は既存album rehearsal schemaに追加する厳密な隔離guard。対象者IDを全員明示＋入力者の確認チェック（1〜100名、重複・未指定・別チーム拒否）。画像/動画は別の内部同意。選手本人と同じチームの現在の全紐付け保護者がそれぞれ許可し、対象者が在籍中・本人アカウントと役割ありの場合だけ予約可能。同意をコーチが代行しない。保護者がいない場合は未成年/成人を推定せず閉じる。成人/保護者不要の確認手順は別途必要で、年齢の入力を安易に追加しない。
- 撮影対象全員、当時の選手/保護者の正確な集合と同意revisionを private 表に固定。現在の同意・紐付け・役割・在籍と等しい場合のみmetadata閲覧・finalize。撤回・再許可、紐付け解除/再紐付け、休退会/再入会、役割解除/再付与で旧写真を自動的に復活させない。未登録や旧未タグ画像は表示しない。写真の実際の人物と申告対象の一致は機械的な保証ではなく、コーチ確認・明示選択を必要とする。
- コーチ・在籍選手は公開されたチーム/グループ内の同意済みメディア、保護者は安全側の初期案として現在紐付く子を含むメディアのみ。コーチにも同意が撤回された画像のプレビューは許可しない（片付け/削除の権限だけ別管理）。個別・archive済room、未所属・休会・他チーム、旧未タグを拒否。チームのmember uploadはdefault OFF、ONでも同じ同意・範囲guardを通る。外部公開は未実装・禁止。
- direct Storage readを全拒否するRESTRICTIVE policy（signed URL発行を介した撤回後の閲覧も防ぐ）。元ファイル名は保存しない。従来の未タグreserveはクライアント権限なし、既存finalize関数にも同意gateが必須。trusted予約/確定workerへの接続は未実装。quota/既存pending/ready/failed状態・削除の保全を維持。
- native PG17.12の通常postmaster・隔離DBで、旧album lifecycle catalogを作成し架空の独立9アカウント/2チーム/複数対象/複数guardian/guardianなし/役割重複なしの負試験を実行。RLS activeをassert。写真/動画を別々に許可・撤回、コーチ代行不可、未指定/重複/別チーム/確認なし拒否、投稿許可OFF/ON、個別・archive拒否、未確定/旧未タグ/直Storage拒否、親の子限定、撤回後のグループ全体遮断、再許可/再紐付け/休会復帰/役割再加入での旧画像復活防止、同意失効後の予約確定拒否・安全な削除準備を確認。**合格**。
- 同じteam advisory lockで同意変更とfinalizeを直列化。native TCP 3接続の競合試験（撤回が先→finalize拒否、finalizeが先→撤回後metadata不可・同一finalize再試行拒否）**合格**。Node pg 8.13.1を隔離一時領域に固定して使用した。
- 再現：`bash scripts/check_album_subject_consent_v2.sh /absolute/pg/bin [/absolute/node_modules/pg]`。第2引数を渡すと競合試験も実施。CIの既存albumワークフローにSQL負試験を追加。
- **残り**：実JPEG/動画の型・容量・ハッシュ/不可変versionを検証する信頼済workerと、閲覧権限を取得時とバイト返却直前に再確認する認証付きプレビュー（signed URLを返さない）、アップロードと削除フェンス、公開先/対象指定・同意管理UI、複数画像選択/容量表示/ページング、実機/実Storage/最新PCバックアップと復元。今回のmetadataテストは実画像・実動画・実Storageやクラウド配信の成功を示すものではない。通常公開、実βDB、実写真、実Storage、課金を変更していない。


## 12/25 07:08 本人決定による設計変更（v3が現方針）
先行する個別同意v2は実β未適用であり、不採用の隔離記録として保持する。本人「いらないよ ノートに注意事項を書けば十分」。撮影対象タグや本人/保護者同意チェックは設けない。ノートの注意事項はチームが周知し、アルバムはコーチ投稿/削除、在籍選手・現在紐付けのある保護者が既存team/group範囲内で閲覧。外部公開なし。現行β155は変更しない。

- `drafts/beta_album_team_photo_v3.sql` はv2と排他的な新規隔離候補。通常postmasterのfresh fixtureで、role/active athlete/active child link/非archive・非個別roomを強制。認証無し・他チーム・退会/休会・解除リンク・不適切なrole/範囲を拒否。コーチのみ写真予約/削除。旧未検証・pending・failed・動画は非表示。安全な一覧列だけ許可し、raw path/hash/Storage直読は禁止。v2の同意テーブル/タグは作らない。
- `drafts/album-photo-service-v3.mjs` は隔離先行写真worker。ピン留め済jpeg-jsの実デコード・圧縮、最大2048px/約4.2MP/1MiB、EXIF等を新規JPEGに引き継がない。認証済actor/sessionをtrusted adapterから取得、team/album/mediaを厳密照合、private objectのimmutable version+size+SHA256をチェックし、実デコード、返却直前に同一sessionと権限/metadataを再確認。応答はimage/jpeg、no-store、nosniff。署名URL・外部公開なし。合成JPEGを使用した18試験合格。実際のedge/Storage/Auth接続は未実装。
- Native PG17.12通常postmasterでRLS sentinelとチーム全体、coach/athlete/linked parent/other team/anonymous/guardianless/休会・紐付け解除/個別・archive/旧未検証・pending/容量・世代不一致・削除を確認。SQL試験は架空Storage metadataであり、実object generationの証明ではない。
- SQL finalizeはtrusted workerが書き込んだ世代/ハッシュの記録と原子的metadata確定のみ。アップロードの実byte正規化→排他的object作成→Storage実versionの取得・readback→同一世代確定を一貫して行うtrusted adapter、削除フェンス、全無料枠との容量調整、実機/復元検証が残る。実動画はデコーダーなしでは有効化しない。
- 既存v1のブラウザ直Storage reader/signed URL経路はv3には接続しない。次は認証済byte endpoint用の一覧・写真グリッド、タップ拡大とコーチ限定投稿削除の隔離UI。写真・動画はノート15枚添付と別。実βや本番・実画像・実Storage・費用変更なし。

## 12/25 07:26 写真ギャラリー隔離画面
- 本人07:23「ベータ版までやろう」。実β接続まで継続する。既存β155はまだ変更していない。
- `drafts/album-photo-gallery-v3.mjs` は2列の写真グリッド、1ページ5枚、日付、タップ再認可して拡大・閉じる、ページ移動、更新、ノートと別のチームアルバム。コーチ権限とtrusted upload/remove adapterがある場合だけ複数（1回5枚・JPEG各1MiB）投稿・削除を表示。曖昧なACKは再送せず一覧更新で確認。退室/ログアウト/タブ非表示/権限エラーで画像URL破棄、ページ移動時も破棄。選手/保護者/閲覧専用は書込なし。
- `drafts/album-photo-client-v3.mjs` はJWT認証付きexact-origin Edgeの候補 `album-photos-v3/list,download` のみ。redirect/cache拒否・厳密境界・最大応答bytesとJSON/画像MIME、ページのscope/重複を検証。署名URL、raw Storage path、サービスキー、ローカル永続化なし。実endpoint未接続、書込adapterは未提供。
- 合成写真だけの320px/125% Chromium Headless Shellで4役（read-only/選手/保護者/コーチ）、2列/5枚/2枚次ページ→戻る、タップ拡大・閉じる、URL破棄、コーチ2枚投稿、削除ACK喪失後再送なし、権限失効・読取拒否・logoutクリア、横はみ出しなし PASS。11 client unit＋既存含む89/89 PASS。実機/実DB/実画像・Storage・費用変更なし。
- 次の実β向け課題：最新実catalogを正確に再現する復元DBに、旧隔離の仮chat/album schemaを直接入れず、新規album専用migration候補を組む。既存 note-image Edge の実認証・session・service-only dispatch・immutable version+hash/Storage readback・上限・削除フェンスを参考にする。全共有範囲と実データ保全、合計Storage quota、free egress/処理上限を確認。実βデプロイはバックアップ/復元と権限・実worker検証を通した後。

## 12/25 07:45以降 現行β向け独立DB候補 v3
- 現行βの読み取り専用catalogでは旧 `team_albums` / `album_media` は存在せず、Storage bucketは既存ノートJPEG専用だけ。対象となるteams・team_members・athletes・parent_links・auth.sessions・storage.objects/buckets・ノートquota/rate関数の**42項目**の依存fingerprintを確認。実β `42:d71668f5c334ae0a547e175b67a3cd06` と最新退出371カタログ再現＋ノート15関数反映後の独立PG17.12 fixtureが完全一致。実ユーザー/画像/秘密値を取得していない。対象範囲のfingerprintであり全provider schemaの複製とは異なる。
- `drafts/album_photo_beta_live_candidate_v3.sql` は既存の旧album rehearsalから独立した、隔離専用の現在schema候補。初期gate OFF、private album/media/rate tables RLS＋browser/service直接ACLなし、service-only固定dispatch。コーチ作成・投稿・削除、現所属のactive選手・active childに紐付く保護者がチーム全体アルバム閲覧（特定拠点/個別/外部公開のUIなし）。session期限/null/actor照合、役割再確認。個人別同意/撮影対象タグなし。アルバム50件・写真5件keyset（日付＋同日ID）、safe list fields。専用private JPEG 1MiB bucketと4つのrestrictive policy、直接read/put/update/delete不可。
- UUID request idによる作成/予約冪等性、書込claim一回、pending不可視、SHA/size/Storage metadata real version照合によるtrusted finalize、実object snapshot照合、withdraw→即非表示→Storage API削除の証明後のみquota release、tombstone保持・再claim不可。未claimのみ期限切れquota release、claimed pendingは保守的に保持。SQL上のhashはtrusted workerからの値であり、実byte検証とStorage API readback/不変version保証はworkerで必要。
- 無料枠配慮：公式 https://supabase.com/docs/guides/platform/billing-on-supabase のFree 1 GB Storage / 5 GB egressを確認。アルバム暫定100 MiB全体/25 MiBまたは各チーム設定の小さい方、既存ノート100 MiB上限と合わせ合計最大200 MiBの予約枠。アルバム月3000 requests/100 uploads/500 downloads、1人1日120/20/60。既存ノートとその他の利用量も含む実利用量・Edge上限を接続前に再確認する。課金やfree plan変更なし。
- Native PG17.12 `tests/album_photo_beta_native_v3.py /path/to/pg17/bin`：依存42 fingerprint一致、退出371不変、隔離フラグなし/二重適用rollback、native RLS active・gate OFF・service-only、6架空actor2team・coach/選手/親/未所属/期限切れ/別session/親リンク切断/休会、idempotency/claim1回/guarded Storage/version/hash/withdraw/削除前release拒否/fixture削除後一回release、同日時7枚のkeyset5+2件、チーム容量・月上限/停止gate PASS。既存ノートの依存fingerprintは適用後も不変。実DBには適用していない。
- 先行CIのalbum workflowのみ失敗：`ubuntu-latest` が26.04となりピン留めPlaywright1.56.1未対応でChromium installが失敗、直前SQL+89 unitは合格。既存他browser workflowと同じubuntu-24.04、install --with-deps chromiumへ修正。新CI確認待ち。
- 次：現候補の固定service dispatchに実JWT/session、rate、normalize JPEG→予約/一回claim→no-upsert PUT→metadata version取得→bounded bytes readback/hash→finalize、許可付きlist/download/withdraw→Storage API delete→releaseを接続するEdge/adapter。未実装のため本番や実βDB・bucket変更しない。実βのdisabled guarded migration生成には、42依存+新規schema/ACL/Storage ACLのbefore/after完全一致とrollback、最新PC復元gateが必要。

## 12/25 08:11 β用Edge/Storage接続候補（β156はUIのみ公開中）
- 最新の実β read-only追加点検で `storage.buckets.versioning_status` の非null text/default 'DISABLED' を確認。依存fingerprintを43項目へ拡張し実β `43:fbb8b98d12e9d9db87035a6a8a0a3340` と再現PG17.12一致。SQL専用bucket非versioned／private JPEG1MiBを明示し各scopeで再確認、既存43/退出371不変。新service-only `upload_metadata` は同一coach/actor/session/album/pending/claim/size/mime/version、`delete_probe` はwithdrawn・同一世代か実object absenceのみ。Native PG試験再合格（誤世代で削除不可、pending metadataの他role拒否、release前absence）。
- `drafts/album-photo-edge-v3.mjs` はJWTを実Auth APIへ確認する構造、exact Origin/CORS/project、issuer/aud/role/sub/session/exp、service-only fixed dispatch、rate、bucket gate、strict request body、bounded response。JPEG実decode/re-encode、SHA256→冪等reserve→一回claim→Storage no-upsert POST→scoped metadata→実bytes readback+SHA/version前後→finalize→再認可。ACK不明pendingは同一PUTを繰り返さない。ready同一requestはhash/size/actual readback/再認可で返す。downloadは権限+version+実bytes/hash確認し再認可前に実decode。no-store、signed URL/パス/秘密は返さない。
- withdrawで即不可視、delete_probeで対象世代のみ、Supabase Storage API `DELETE /object/{bucket}` + prefixes（公式storage-js remove実装に準拠）→absence確認→quota releaseとtombstone保持。path-based APIにversion conditional deleteは仮定しない。immutable append/no-upsertと1回claim・再PUTなしのtrusted workerのみという契約が必要。喪失ACKは自動再送せず、次の明示確認でabsenceとreleaseを検証。実Storage/provider contract・Edge bundle・actual backup復元は未検証。
- Mock Auth/REST/Storage HTTP と実JPEG codecの 10 tests PASS（作成→投稿→親選手閲覧→コーチ削除、冪等、ACK喪失、hash/世代/scope/リンク/session失効、gate/容量率・外部origin・偽actor・破損JPEG拒否）。全album 99単体PASS。合成画像のみ。実DB/Storage/Edgeは変更なし。β156ではこのアルバムはまだ利用できない。
- 次：native SQL RPCとHTTP mock Storageの一体リハーサル（service role/session、PUT readback、delete probe、同時claim/rate/caps）、browser client writes/album選択作成、iPhoneでの画像圧縮と容量表示。実β disabled guarded migrationとEdge package、最新バックアップ/復元、provider storage API契約と安全な架空試験許可、現β156から最小UI接続を実施するまで公開しない。

## 12/25 08:27 実SQL＋Edge＋写真ハブの一体候補
- `tests/album-photo-edge-native-v3.py /absolute/pg17/bin /absolute/node_modules/pg`：現行β157と同じ43依存/退出371の再現 native PG17.12 に新候補を隔離flagで作成、合成JPEG・固定JWT fixtureと模擬Storage HTTP、実service_role SQL dispatcherを同じ処理で接続。役割/所属/期限・link切断・session mid-read失効・hash改変・object generation変更・withdraw後の誤世代削除拒否・PUT ACK喪失 pending quota hold・DELETE ACK喪失→明示確認 absence release、競合した同じ requestId のPUTは実DB一回、画像とSHA一致・削除後非表示・kill gate、全PASS。実Cloud Storage/AUTHは使っていない。
- Browser clientの読み取り専用default維持、writeEnabled明示＋サーバーready canManage＋current membership role coachのときのみ create/capacity/upload/remove。JSON/バイナリJPEG送信、exact origin、CORS cache-control許可（preflightテスト追加）、no-store、secret/pathをbrowserに返さない。
- `album-photo-hub-v3.mjs`：チーム・アルバム選択、コーチのみアルバム名称作成、容量表示、2列一覧/日付/ページ、タップ拡大、写真複数追加・削除。保存ACK失敗時に再作成/再投稿しない、切替/非表示/logoutでURL/旧表示を破棄。選手/保護者は閲覧のみ。新 `album-photo-normalize-v3.mjs` はJPEG/PNG/WebP＋端末がdecode可能なHEIF/HEICをローカルで正規化JPEGに、元12MiB/24MPまで、最大1600px/1MiB。5枚を全件正規化後に確認して順に送信、サーバーでも再decode/正規化。HEIC実機対応は未検証、非対応端末ではJPEG/PNG案内。動画は未実装。
- Test `tests/album-photo-hub-browser-v3.mjs`: browser→actual Edge HTTP via mock provider、320px Chromium Headless Shell coach/athlete/parent全3、Linux WebKit同3 PASS（WebKit routeのBlobを同bytes ArrayBufferへ橋渡しするtest限定adapter、実iPhone未検証）。コーチ作成→PNG2枚圧縮画像→一覧拡大→削除、parent/athlete閲覧のみ、logout・横overflowなし。旧gallery4role PASS、全album unit101/101 PASS。CIにhub Chromium regression追加。
- β157は種目/学年UIのみ実公開、albumの実DB/Storage/Edgeは未接続。次はprovider contractの最終確認と disabled guarded migration before/after fingerprint（43/371完全維持、新規tables/ACL/Storage policy/dispatch/role/constraints/indices）・rollback/restore rehearsal、Edge包材、実β専用安全な接続試験。本人がPCバックアップを担当、実データ/通常本番・課金なし。

## 12/25 09:00 β161公開・アルバム初期OFF移行候補と実Edge
- 実β専用 read-only fingerprint: 43:fbb8b98d12e9d9db87035a6a8a0a3340 既存依存、371:30da79c1292ff48991ebb5f1d2350668 既存退出、album新規0:d41d8cd98f00b204e9800998ecf8427e、既存bucket1（ノート）、アルバムbucket/表/objectsなし。β Storage全object件数0/byte 0、組織Free。実全プロジェクトの累積egressは未確認。Freeの未cached 5GB/ cached別5GBは https://supabase.com/docs/guides/storage/serving/bandwidth ; 本候補は従来の100MiB総予約、25MiB/チーム、月3000req/100upload/500download、個人日120/20/60の保守上限、実課金/設定変更なし。
- 新catalog `scripts/album_photo_release_catalog_v3.sql` は新表5/全列・effective列/表ACL（service含む）/関数owner・hash・ACL/constraint/index/trigger/4Storage restrictive policy roles/body/新bucket設定。独立PG17.12 before 0:d41d8cd98f00b204e9800998ecf8427e → after 72:8a55b09e0e00f2150bca3823918b5afe、43/371不変。 `scripts/generate_album_photo_guard_v3.py` 出力 `drafts/album_photo_guarded_beta_20261225.sql` SHA cf0bcb5f35ad73368b0204df746b1a7005ca841165d6aaed68779cabed06d0fb。新規表は空・gate OFF・bucket private／versioning DISABLED、既存ノートや他行を変えない。lock timeout5s/transaction/前後独立digestとanon/auth/service sentinel。RLS検査はpostgresで取得したOIDを使い、private schema usage付与をしない。仕様差があれば全rollback。
- 実行: `python tests/album_photo_guarded_release_native_v3.py /path/to/pg17/bin`。独立nativeの既存架空チーム/コーチ保全。before依存drift拒否、after ACL注入rollback、初期OFF正常権限、同migration二重適用拒否、native pg_dump custom/pg_restoreで同一rolesを使った完全架空DB復元(43/371/0)、復元DBへexact guard成功(72)、rich lifecycle transactionalテスト、再復元で43/371/0と既存行hash一致。本人PCの実バックアップまたは全実データの復元を証明したものではない。
- 実β新規 standalone Edge `album-photos-v3` v1 id 744796b8-8543-4c43-8694-db923a4a6222 SHA 72cb84bd54920b1510b3deb7a02a34ec3c72cd527b5ce8b3036e759cfd655a97 verify_jwt=true ACTIVE。entry exact project/origin/standard server env/ピンnpm:jpeg-js@0.4.4、秘密値の取得/記録なし、DB gate未接続なので動作OFF。pack `scripts/package_album_photo_edge_v3.py` 出力bundle SHA 465adac23f38fcf08430dea2b348c0a6fb4187c2a3b163d76415c24150a61beb。Deno 2.5.6 check pinned npm dependency、exact entrypoint loopback/外部ネット権限なしで正Origin preflight204・誤Origin403・無JWT403。実Edge正Origin CORS204/allow-origin exact/誤Origin403/無JWT401/公開anon JWT403。本人の実JWT/画像/ストレージ/データは一切使っていない。
- この時点で実DB未適用、β161画面アルバム未接続。次: 新規OFF migrationを実β限定でatomic gateに従い適用、実事後fingerprintを照合（承認要求なら一回だけ、拒否を迂回しない）。ONには本人PC backup/restore確認・安全な架空テスト範囲・実Storage/role/Authの試験と接続UIが必要。旧local albumの画像を自動移行・削除しない。実ユーザー行変更、本番、費用変更なし。

### 09:01 実βの初期OFF migration適用済み（再適用禁止）
専用βプロジェクト ueyiqauadzsghsvwchhj で fresh before 43/371/0一致を再読取後に `album_photo_guarded_beta_v3` を適用成功。事後catalog **43:fbb8b98d12e9d9db87035a6a8a0a3340 / 371:30da79c1292ff48991ebb5f1d2350668 / 72:8a55b09e0e00f2150bca3823918b5afe** 完全一致。bucket2（既存ノート＋新private album）、album_objects=0、enabled=false、albums/media/months/actors全0、実ロール負sentinel同一transaction成功。実ユーザー、旧データ、通常公開版、課金を変えていない。写真アルバムはまだ実使用OFF、次はβ162を起点とした安全なUIと実Storage/Authのテスト、ONの権限範囲確認。実PCバックアップ未確認で、既存の実Authや実写真未テスト。既存ローカル試作を削除しない。**このmigrationを再実行しない**。

### 09:13 β163配色上のβ164アルバムUI候補・隔離実入口合格
- `scripts/prepare_beta164_album_hub_v1.py` β163 exactから連絡タブに「チームアルバム（写真）」折畳候補。実βorigin/project固定・権限集合/uid/token/revision/tab/team/hidden check、明示open時だけdynamic import、close/leave/team switch/logout/pagehide/visibilityで破棄・旧画像を見せない。4 reviewed modules、端末画像正規化、1回5枚・2列、コーチだけ作成/複数アップロード/削除、選手と保護者読み取り、既存ローカル試作/ノート/SWは維持。候補index SHA 44614d9b1554b5c9f550388f2a67c1666f4cf3e2520bcae05c6691b4b87ab658。
- `tests/beta164_album_site_browser.mjs`：実βHTML login→連絡→album、全HTTP route interception。actual Edge候補呼出→mock Auth/Storage/SQL fixture。gate OFF時書込不可、coach架空アルバム作成/ブラウザCanvas由来PNG2枚→実candidate JPEG normalize→一覧/拡大/削除、別チーム拒否、親/選手閲覧のみ、非表示/再表示/閉鎖/別tab/logout、320px125%横はみ出しなし3role PASS。実環境に一切fixtureを送っていない。
- 実β163は配色UIのみ公開、album UI候補β164未公開・gate OFF。実β専用DB/Edge接続済、実PC backup/実Storage・実Authの指定架空テスト範囲、実機/利用開始確認が残る。保留せず可能な検証を進めるが、実選手・保護者データを使った自動試験をしない。

### 09:16 初期利用開始/緊急停止の候補作成と隔離合格
- 実β専用private bucketに匿名/公開anonでbucket metadataと架空存在しないobject pathのGETのみ（全400、実パス/画像/書込/一覧を使わず）。SQL実権限と4restrictive policyは既にguard確認済み。これは実ログイン書込の成功ではない。
- `scripts/generate_album_photo_enable_v3.py` 初回利用だけのON SQL `drafts/album_photo_initial_enable_beta_20261225.sql` SHA d680fcc1ec07657274096ca8771ca68326fbc299e8271ca3776f7bb3e7a19021。緊急停止SQL `drafts/album_photo_emergency_disable_beta_20261225.sql` SHA d76d5cc8a091ffab829bc846312886d90a4ef5d687ad64a5b1a2b6ad4c3c2070。43/371/72 exact前後、初回空/OFFのみON、sessionless actor拒否、ACL確認、重複初期ON拒否。OFFは新しいgateのみ、画像や予約や履歴は消さない。コーチ・選手・親の実行権限は既存dispatcherで毎回再確認。実DBにはまだ両方未適用。
- Native PG17.12 guarded full fictional pg_dump/restore、initial ON→duplicate拒否→OFF→既存架空album行があるとON拒否・OFFで保全→元dumpへのrestore、43/371/72の同一性/既存データhash、実効role/lifecycle/include previous rollback tests PASS。実PCバックアップの証明ではない。
- 本人09:15「つぎいこう！」、09:16に最新PCバックアップの有無を一度だけ質問。確認待ちでも他の改善・リリース準備を継続する。実Auth・実Storageへの安全な投稿/削除検証は、本人が選ぶテスト範囲と新規の架空素材のみ。実選手や保護者の情報を勝手に試験に使用しない。β163公開中、β164 album UI候補合格・未公開、実gate OFF。
- 09:17 本人バックアップ有無の回答「わからない」。現行の初期OFFを維持し、利用開始SQL/β164画面未公開、本人がPC確認できるまで再質問や催促を繰り返さない。ほかのβ改善・テストはそのまま続行。実β163の既存機能・画像データに変更なし。

### 2026-12-25 09:28 JST — pending album UI rebased
Actual beta 164 is the independent scoped location administration improvement, not the album. Rebased the gated album UI candidate on exact beta 164 index SHA-256 566d52ed51578d23ab4a1d5eeaf3c36da5409ba2998c71b0bb87105660b68e68 using scripts/prepare_beta165_album_hub_v1.py. Candidate index SHA-256 4ef856f9a821c034eedeb14c1774cef601bf706348196f4c7460924123627a9c. Repeated fully intercepted synthetic browser test passed coach, athlete and parent. The initial run had a parent visibility timeout; the isolated repeat passed, so continue verifying before release. No actual publication or activation. User answered PC backup status unknown at 09:17 JST; keep actual album usage OFF and continue other improvements without repeatedly asking.
