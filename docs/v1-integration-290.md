# β290 追従・合同練習の確認ページ

#113 e962334 と配信中の β290 index.html が一致。#118 の実接続が必要な処理は隔離したまま。通常画面には配信しない。公開β用には架空データだけで完結する demo-joint-290.html と demo-joint-290.mjs のみ追加する。既存の予定メモ確認ページへはコーチ表示から遷移できる。通常のβ290、認証・通知・キャッシュ・DBの変更はない。

## 再現

同じβ290の配信元 dist を用意し、空の作業先を指定する。以下はローカルのみ。

```sh
python3 scripts/stage_v1_rc240.py "$DIST" "$NEW_DIR" --beta290
python3 scripts/build_joint_demo_290.py "$NEW_DIR" "$DIST"
python3 tests/demo_joint_290.py "$DIST"
python3 scripts/check_beta_auth_release_v1.py "$DIST" --chromium "$SAKURA_TEST_CHROMIUM"
```

NEW_DIR は隔離用。配信内容のコピー元にしない。確認ページは対象選択、日付計算と編集UIを既存候補から取得。データはタブ内のみ。表示切替は見え方の確認であり認証や権限の実証には使えない。再読込で破棄する。外部リクエストは CSP で禁止。実ユーザーの操作・入力を求めない。

- Chromium・WebKit で拠点と学年の組合せ、個人追加、重複時の再操作、対象編集、選手と保護者の表示、取消、毎週固定3回、再読込、320px幅、外部通信なしを確認。
- 隔離したβ290統合候補で日誌コメントは両エンジン、合同練習の三役と対象外・失効はChromiumで合格。
- [β289の実接続条件](v1-integration-289.md)は継続。公開ページの切り戻しは今回追加した2ファイルだけを除いた配信物で行う。モコの後続更新を上書きしない。
