# 2026-12-25 β162 — ランキング・チャット・氏名選択
本人09:02「毎回チームランキングが開いた状態」「黒背景がみにくいし統一感はない」「名前だけでいい」。
- ランキング親detailsの初期openとrecords画面描画時の強制openを廃止。必要時自分で開く、別タブへ移動・ログアウトで閉じる。既存のランキング・公開設定は維持。
- 黒いsticky demo headerスタイルは body>header に限定。実チャットタイトル/履歴ヘッダはdiv＋透明/白背景、pink系見出し/枠、固定しない。旧moduleとSWは保持し新moduleのみ参照。
- 日誌選手pickerに氏名のみ。完全同姓同名だけ番号を付け、行IDで選ぶ。既存選手詳細・学年や種目は変えない。
- 320px125%合成：初期/戻る/閉じるランキング3role、氏名と同姓同名区別、白背景style regression、チャット全送受信/設定/未読/ACK/通知/logout regression合格。実iPhone未検証、既存DB/本番/課金変更なし。
- site source b7843f9d7f1912e6e44d4148c134d2fc86bc6edf, index SHA a1877a0d7e8e57c84db42a808133d24695c2a692804787295f60c45c3d2ed781, newmodule a92b340b1496421a4ef2d8c6ba783aaabe4df1848c34aba4c3dd7ba2624a40ef, version appgprj_6b2380ffc6188191a9feb6bcc3224176~appgver_426ace67618081918cc457b8aa99a7f2, deployment appgdep_6b2db3473224819190a9d698085e2236 succeeded。
