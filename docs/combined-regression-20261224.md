# 12/24 00:45回 — 統合回帰・βビルド検証
対象は実β91、統合パッチv17（#111 9d479bf基準）。最新#112 2e1683b、Codex#105 008a6f3、コメント変化なし。公開indexの競技記録カード、ランキングカード、練習量ランキング選択から集計までの関数が統合repoと一致。
- 旧連結テキストに依存してマラソン2:35:08.125の承認待ちを待ち続けた全体テスト：実際に登録されたIDのカードを特定し、同じカード内の大会名・種目・記録・承認待ちを独立かつ完全一致で検証。登録回数、同一ID再試行、重複拒否の従来テストをすべて維持、冬/春とも合格。
- 練習量ランキングの全件取得fixtureを現在の選択列（id,name,grade,event）と拠点/全拠点RPCのathlete_idに合わせた。0人選択と2人・解除・ボタン無効、7本/21本の同一カード順位、集計条件変更で結果クリア、実RPCの対象選手と拠点の照合を維持。現役ランキング・保護者共有・返信承認も回帰。fixtureのmissing multiple/mineを補い、投票権限エラーは固有文言の厳密確認、既存アクセス取消/空続き/再取得テストを維持。
- 通常の隔離βビルドで既に未使用の親アクセスデモ専用moduleを必須アプリmoduleと誤認して構築テストが失敗した。inline招待案内を確認し、デモを含まない通常ビルドだけで未使用moduleをコピーしない。元moduleとデモはrepoに残す。実βへの削除・再デプロイはしない。
- `REFLECTION_SOURCE_ONLY=1 SAKURA_TEST_CHROMIUM=/tmp/chromium node tests/reflection-052/browser.mjs` **全体合格**。ビルド型 `SAKURA_TEST_CHROMIUM=/tmp/chromium node tests/reflection-052/browser.mjs` **全体合格**（build test 7件、架空Auth/REST、オフラインPWA、登録・ログアウト/他タブ保護も含む）。`tests/competition_record_cards_browser.py` 3役割＋デモ、`tests/ranking_picker_v1_browser.py` 1003選手・上限/部分エラー・デモ合格。テストの削除やアプリの権限緩和なし。
- iPhone WebKitブラウザは公式配布が取得できたが実行環境にlibgtk-4、libgraphene、libwoff2decがなく起動不可。システム変更依頼や追加課金なし。iPhone/Androidの実端末・実DB未確認。320px/125%等の架空Chromiumテストは継続。
- この回の変更はtests/reflection-052/browser.mjs、tests/test_beta_build_052.py、scripts/build_beta_052.pyと引継ぎ文書だけ。実アプリindex/DB・実β（91維持）・通常サイト・GitHubの公開ブランチ変更なし。
