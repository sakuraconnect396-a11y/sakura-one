# β106 ノート画像の認証付きHTTP統合候補（12/24 08:22 JST）

β106の公開変更は架空画像デモ、そのプレビューモジュール、画像クライアントのデモ用表示コードと更新番号だけ。実ログインのノートJS、DB、Storage、実ユーザーは変更していない。
https://sakura-one-beta.sproutingchicory65.chatgpt.site/demo-note-images-v1?v=106&fresh=0823b

## 実装
- `createTeamNotes052(...,{requireAudience:true})` は正式cutover前提のモード。旧列不存在/古いschema cache/不明なreadinessでも共通表示へfallbackしない。移行前の既存モードを保持。
- 画像は明示サービスのready確認に成功した場合にだけ表示ボタンを用意。本文は独立して読み取れる。画像追加ACKのIDを最新一覧に確認し、応答切れは自動再送しない。画像一覧・容量・ダウンロードの範囲は既存サーバーの権限と版確認に従う。ページ・再読込・チーム・役割・ログアウトでobject URLを破棄し、古い応答を採用しない。
- `note-image-http-client-v1.js` は固定同一originのPOSTだけ。現在のBearerをメモリから取得、cookieは送らずredirectを拒否、no-store、MIME・UUID/同一team/note/id・JSON16KiB/画像1MB上限・JPEGシグネチャ・容量/枚数/ACKを検査。送信後にセッションが変化した応答を拒否。localStorage/公開画像URL/自動再送なし。
- `drafts/note-image-http-v1.mjs` は候補HTTP境界。デフォルト無効、明示origin、ルート/method/JSONキー/MIME/UUID/版/サイズ、JWT検証済みactorを要求、信頼済みrate limiterも要求、匿名/他origin/不正認証/上限拒否、エラーに個人IDやStorageパス・tokenを返さない。JPEGアップロードのbodyは1MB・JSONは4096バイトまでストリーム読み取り、ダウンロードはprivate no-store, nosniff, inline。既存 `createNoteImageServiceV1` のJWT・RLS・immutable version照合・実JPEGデコード/再エンコードを呼ぶ。
- **実サービスの残課題**：JWT検証およびcaller-RLSの実Supabase adapter、private SQLの限定サーバー通信、Storage実オブジェクトのversion/サイズ・非上書き・権限失効検証、実rate limiterと無料枠合算、サーバー接続・実端末を別途確認。現在は架空adapterであり実DB/API/Storageに未接続。既存アルバムや画像なし本文・既存記録を変更しない。

## 再現
`scripts/prepare_note_images_fixture_v1.py` はβ105/106の厳密なindexと旧ノートmoduleのSHAを確認。厳密cutoverだけは `--strict-only` で実サービスなしの隔離候補。画像試験は **HTTP loopback 127.0.0.1:8765限定**、実API origin/keyを固定架空値に置換、connect-src self とform-action none、SW無効、既存別rehearsalを無効、外部通信なし。通常公開に使わない。
1. `python scripts/prepare_beta106_fee_integration_v1.py <exact beta106 checkout> <new output>`
2. `python scripts/prepare_beta106_ranking_integration_v1.py <output/dist> <new output>`
3. `python scripts/prepare_note_images_fixture_v1.py <dist or combined output> <new output>`
4. `node tests/reflection-052/note-image-loopback-server.mjs` を同じ隔離実行環境で起動後、`SAKURA_TEST_CHROMIUM=... python tests/note_image_http_beta106_browser.py <new output>`。サーバー終了。架空ユーザー/画像だけ、実認証なし。

SHA256:
- β106 index e8757b20ba254373a25df2bc71176287b0ffc09478249795615c3646cb10ec74
- 月謝 d5c8847d82c6c20686fdc8d593aab56a8319c5ca325c9fd0a6c32079deaf68dc / rankingのみ 64214654103838d04bb700d94cabd1f2c4f2b1d0e8745bb598ee625b716bbcdc / 合成 b98712ab48b4b4c853dc9a8525c68cfff622980e8a4b3053b7fd3b5b9e7587e3
- 完全架空loopback index 275800f65871da41aa653f23d36c82a518106516dabb78806d89d1ffbf21d634 / 合成loopback 38ee448ec56ed78442dfafdd363160e60b5cfdb9e77ce033231c128c92af4dad / strict-only合成 1ac8d837dbef4c70424a8cce722b6e130d2e85b87ebd6718755c8a8dc83d02fe
- JS team-notes login候補 7d2b9e45388b09f5b2825543958ddbd91e90a7b30cc9ad180fa41d5c89ec232f / note-images 1f527e8e053760efed210b5588792915e42a908731f81f8c4b67828690d73de0 / HTTP client 092153d0a56bedb35eb864ce9e1656e363123534230add19f5eec29c6e341817 / HTTP handler 590ea9a7d792621cbb730ea9460b174e27fb5270890b4ab74a5c6c2f7b6ab3de
- 画像demo HTML 97af3a27af8bdf24a39e6f0ba6632d91209cd2eaf739624dcbbfa2fe1fd34441 / 実ログインmodule不変 356799a5de2ff1f6fa311517de6c7b8c782178e36126fcb724f619419ea4e71c

## テスト済み
- 実β105基準＋β106月謝/ランキング合成の実ログイン入口（架空Auth/REST、実local HTTP、320px125%）で画像追加2件（1件ACK喪失→readのみ）、ready拒否・strict旧schema拒否、ノート再取得時リソース破棄・ログアウト、選手・保護者の公開先、保護者はreadのみ/権限応答拒否で消去。実API呼び出しなし。
- `node tests/reflection-052/note-image-http.mjs` HTTP境界と実JPEG再エンコード、偽Bearer・他origin/method/不正キー/上限/偽MIME/rate limit、ロール/版/リンクや公開先相当の拒否、download後の権限再照合、archive/withdraw、no-store、logout遅延、明示無効。サーバーfixtureはメモリDB/Storageで実JWTや実Storageを証明しない。
- 最新画像デモ3枚・不正SVG/容量・権限と取り下げ応答切れ、既存PGliteノート公開先/画像SQL/実JPEGサービスmock、strict-only合成のノート105/70/版/未知/権限・月謝7操作・ランキング3指標/同意。実機・WebKit/実Auth/RLS/Storage/無料枠は未検証。
