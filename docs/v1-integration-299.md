# PR #118　β299統合結果

#118 の 82cada5 に #113 の 8d21150 までを統合。β291のけが履歴、β293〜299の改善を収録。β292は前回の架空合同練習の独立デモで、通常画面の差分なし。以降のモコの変更は対象外。

- 公開β299から取得した43資産を scripts/v1_rc299.sha256 と照合。入力 index.html は c6f19955c520f26d37f9f6452e5afbedb45881197db5209db1a124265d2e8b66。
- 招待再照合と出欠処理を加えた隔離試験用 index.html は 8443893ff7254a02fe632967840ee6495109302373172f6979062c82f171ceac。再構築結果も全ファイル一致。メモv2は無効のまま。
- 架空三役で Chromium 11件、WebKit 11件、計22件合格。けが履歴、朝の体調確認、日誌集計、ペース計算、出欠の拠点・時刻、休みの対象児、複数日練習の日誌日付、体調グラフを確認。合同練習の対象変更・取消・対象外・権限失効・兄弟切替と、通常練習の原則参加・欠席・振替・大会回答も確認。

## 再現

公開β299の対象資産を含む入力フォルダと未作成の出力先を指定する。Playwright両エンジンと SAKURA_TEST_CHROMIUM が必要。

```bash
set -e
python3 scripts/stage_v1_rc240.py "$SNAPSHOT" "$NEW_DIR" --beta299
export SAKURA_BETA_DIST="$NEW_DIR"
for engine in chromium webkit; do
  for suite in tests/beta{296,297,298,299,291,293,294,295}*browser.py tests/{joint_scope_289,joint_family_269,v1_weekly_plan}_browser.py; do
    SAKURA_TEST_ENGINE="$engine" python3 "$suite" "$NEW_DIR" --app-only
  done
done
```

公開、実DB変更、実通知、実機試験は行っていない。実接続の条件は [β289統合記録](v1-integration-289.md) を継続。配信用ビルドではない。
