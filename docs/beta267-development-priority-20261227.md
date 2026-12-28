# β267 目標・成長画面の表示優先度

2026-12-27、本人最終改善指示「新機能より操作性・視認性」「保護者は子どもの成長優先」に沿う小さな表示変更。公開β266のHTML SHA256 `f9eec152fbb75ee3087dbd5aaf493113fde32add6c0d0e3114d1ae2f81668e14` に限って再生成。PR #118 の出欠内部処理・予定の対象者指定は触らない（確認時 52dc7cb、β265統合候補、公開保留）。

## 実画面で確認
架空3役割で記録→目標・大会（選手・保護者はホームの目標ボタン）を開くと、β266ではペース計算の全入力フォームが目標記録より上に展開され、390pxの1画面に目標が入らない。家族の成長レポートは大会標準、達成履歴の後。β267は共通のペース計算を初期折りたたみ1行にし、必要時に開けるようにした。入力・計算結果を折りたたみだけで消去しない。保護者の既存成長レポートを目標記録の次へ移動。コーチ/選手の標準記録・成長レポート順は維持。既存ピンク配色・ネイティブsummary、44px以上の操作領域、文字拡大で折返し。追加の画面やボタン、機能削除なし。

スコープは既存 memberRole==='parent' の対象だけ。チーム・子ども選択、本人・コーチの既存登録、共有同意、readHealth、成長集計・出欠処理・作成・保存API、既存保存データは変更しない。保護者目標/標準登録不可は従来どおり。実DB・実利用者・通常本番・費用・通知変更なし。

## 再現・確認
```sh
python scripts/prepare_beta267_development_priority_v1.py <exact-beta266-dist-copy>
SAKURA_TEST_ENGINE=chromium python tests/beta267_development_priority_browser.py <dist>
SAKURA_TEST_ENGINE=webkit python tests/beta267_development_priority_browser.py <dist>
python scripts/check_beta_auth_release_v1.py <dist> --chromium "$SAKURA_TEST_CHROMIUM"
```
- β266は --baseline で三役の問題を確認。390px通常の旧・新スクリーンショットで目標が先に見えることを確認。
- 320px/125%、390px/200%の幅、三役の計算、入力保持、既存保存の架空API、親子切替、権限、ログアウトを確認。実機・実アカウント・実DBでの操作は未実施。
- 合成fixture のみ。既存権限とDB/schemaを変更する候補ではない。

関連回帰：β200親子切替・遅延・拒否・ログアウト、β192集計、β244成長グラフ、β169選手/保護者PB導線はChromium・WebKitで合格。β146目標登録・標準登録、β166コーチ/兼任PB導線もChromiumで合格。β169の旧テストはβ266でも兄弟選択を経ず失敗するため、β236以降の既存選択ダイアログから明示的に同じ子を選ぶ手順を追加。旧β266および新β267に対して両エンジンで成功、アプリのPB処理は変更していない。

最終配信一式の認証ゲート Chromium / WebKit 各10（計20）合格。HTML `12cea169a4d83bdf8d85da35b1e233c9067d937e9e6212b1fee1b82de5ac1f4d`、artifact `89ab4ecff83b68588b7cd3d747e6bf6212d00d10e7570bb9108f9f29c662369b`。
