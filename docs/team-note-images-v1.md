# ノート画像添付 (v1 候補・実DB未導入)
2026-12-23。既存の team_notes_052 の本文/画像なしノート・旧アルバムは不変。先に掲載し、画像を表示・追加する。選手・保護者・共通の公開先を本文と画像で揃える。最大3枚、JPEG/PNG/WebP は端末で長辺1600px以内、1MB以内JPEGへ変換してプレビュー後追加。元画像・ファイル名・EXIFを保存しない。HEIC等は非対応（実機の写真選択変換要確認）。画像は1枚ずつ開く画面から取得、遅い応答/ロール変更でプレビューを破棄。失敗後は更新して結果確認、勝手に再送しない。

## 実装と安全性
- `note-images-v1.js` は画像サービスを明示渡しした場合のみ mount。通常ログイン画面は渡していないため画像機能を有効化しない。
- `drafts/team_note_images_v1.sql` は隔離候補。ノート公開先RLS依存、ready画像のみ、選手退会・保護者紐付け解除・ノート取り下げ/公開先変更で不可。非公開専用bucket、既存アルバムには変更なし。storage.objects の restrictive policy により一般ユーザーの直接読取・署名URL発行・アップロード・削除を禁止（他bucket不変）。
- 信頼済みサーバーだけがJWT検証済み実行者と現在のコーチ所属/ノート版を照合し、予約と一意pathへの非上書き保存、画像形式・実バイト・version確認後にready化。 `drafts/note-image-service-v1.mjs` と `drafts/note-image-jpeg-codec-v1.mjs` はサーバー候補。独立デコーダで画素から再エンコード（EXIF含むメタデータ除去、制限超過/破損拒否）。取得は毎回ユーザーRLSと同一IDを照会し、immutable object取得後も権限検証。署名URLではなく no-store の認証済みJPEGレスポンスを返すこと。
- 予約をグローバルロックで直列化し、1MB/画像、3枚/ノート、25MB/チーム、100MB/プロジェクト（予約や取り下げも算入）。無料枠を使い切らないよう暫定上限。アルバム・既存ストレージ、帯域の実使用量と合算してリリース判断。上限超過で課金を発生させない運用・監視が必要。失敗予約は安全側に容量算入したまま。個別の画像の取り下げ/孤立予約クリーンアップ、残容量の案内、サーバー側リクエストサイズ・レート制限、実際のStorage APIでのversion一致を次の工程で検証する。
- **未検証**：実Storageスキーマ/メタデータ・storage.objects versionカラムとサービス権限を最新カタログで照合、JWT verification、private SQL service accessの実接続、実upload/download/同時競合、実際の無料枠、失効後の取得、サービスデプロイ、iPhone/Android実機。準備・権限・無料枠確認なしには有効化しない。署名URLの有効期限問題回避のためユーザーの直接Storage SELECTは不可。取得済み画像のスクショや端末の保存は後から無効化できない。
- [Supabase Storage RLS](https://supabase.com/docs/guides/storage/security/access-control) と [private buckets](https://supabase.com/docs/guides/storage/buckets/fundamentals) 参照。現行changelog確認済。

## 検証
- `node tests/reflection-052/note-images.mjs`: PGlite隔離fixture、先行ノートRLSとprivate bucket・権限/公開先の変更/失効/保留・サイズ/版/3枚上限・直接アクセス禁止。
- `node tests/reflection-052/note-image-service.mjs`: JPEG実デコード・再エンコード・EXIF除去・破損・古いrevision・コーチ以外拒否・取得直後の権限失効をサーバー候補のmock adapterで確認（実Storageではない）。
- `SAKURA_TEST_CHROMIUM=... python tests/note_images_demo_browser.py`: 架空画像、320px・125%のプレビュー/圧縮/不正SVG拒否/最大3枚・選手/親別表示。実通信なし。旧ノート公開先デモも回帰合格。
- デモのみ配信可能。実ログイン版、DB、本番サイト、既存アルバムには反映しない。

## 17:45追記 — 画像取り下げ・容量確認・予約の安全な期限切れ処理
画像は個別に「この画像を取り下げる」ことができる（コーチのみ、対象チーム/ノート/画像IDと現在のノートrevision・所属を再確認）。選手・保護者の再取得を止めるが、本文と元の添付レコード/バイトは編集や物理削除しない。過去の保存済み端末画像は消せない。通信断で結果が分からない場合、同じ画像IDを読み取って確認する。勝手に再送しない。ノートを読めない状態と画像0枚を混同しない。既存公開先制御/ノートの取り下げも維持。添付可能枚数・チームの有効残容量はコーチだけに表示、サーバーで再確認してから書込。取り下げ済み画像は容量に残る。

予約（pending）は、Storage PUTの前に一度だけ `private.begin_note_image_upload_v1` の成功確認が必須。成功応答を失った場合はPUTもclaim再試行も禁止。期限切れ候補 `private.expire_note_image_reservations_v1` は最大100件・同じグローバル予約ロック・行ロックでpendingのみに作用する。1時間経過後、claimがなく専用bucketにobjectも存在しない予約だけ枠を解放（状態はexpiredで保持／path再利用なし）。claimあり/既存objectありは遅延PUT等の可能性があるので枠を保持してexpiredとし、完成処理を拒否。既存ready/withdrawn・アルバム・画像バイトは一切削除しない。容量案内は未完了保留分を表示。実Storage通信の中断確認・孤立物の物理消去（Supabase Storage APIを使用、直接SQL DELETE禁止）・実無料枠合算/監視は未検証なので、実環境での自動処理開始や容量解放には別途検証が必要。SQL候補は隔離 fixture 専用で、管理スケジュールは未設定。

`createNoteImageServiceV1` にlist/withdraw/capacity、claim契約を追加。listAsUserはユーザーRLSでノート自身が閲覧可能かを確認した上で画像一覧を返す。権限なしはnull/失敗、許可された画像0枚なら[]のみ。サーバー側ユーザー認証/実DB/Storage接続 adapter は依然未導入。

テスト：PGliteで選手/親/別チーム・古いrevisionの取り下げ拒否、取り下げ後再取得不可・バイト保持、未claim期限切れのみ容量回復、claim済/謎object容量保持・遅延完了拒否・上限・不許可メンテナンス拒否。JPEG実コーデック+mockサービスでclaim失敗時PUTなし、listの失効/空区別。320px125%架空デモで3枚→1枚取り下げ、送信後応答喪失→読取確認成功、送信前エラー→残存表示＆自動再送なし、親に2枚だけ、操作ボタン非表示。実ログイン版は未変更。

## 12/24 08:51 更新
HTTP/実Supabase adapter候補は `docs/note-image-supabase-adapter-v1.md` 参照。旧SQLのfinalize候補をSHA-256結合版に変更、専用非ログインworker role、認証server＋session照合、Storage metadata/byte/版検証の実装候補を揃えた。実DBやStorageには接続していない。既存旧候補を再実行しない。
