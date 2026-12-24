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
