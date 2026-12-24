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
