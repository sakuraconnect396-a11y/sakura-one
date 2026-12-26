# β219 休養日を簡単に記録
β218公開ソース acedc6f4ca8ab4c8d7b402b0716d2424425781d2 / HTML SHA 293acda02c204e6a91b9fc155b91a9ec13a7416025a167da0835be5e57308d39 を起点。新規日誌で休養日を選んでも内容必須のため保存できない挙動を架空再現。
既存の休養日選択 session_kind=rest の場合に限って自由記述は任意、空欄の場合は明示選択に対応する「休養日」を既存の必須detail形式へ保存。種別未指定なら既存の休養タグをつける。入力済の内容や任意感想・疲労等は維持。通常時の必須制御、既存の過去日誌編集、親閲覧専用、ACK照合・同一ID再送・下書き取り消しを維持。休養日と矛盾する種別、正の距離/時間、入力済の練習強度は消さず確認文を出し、送信しない。休養日指定を解除すれば入力はそのまま。
照合：drafts/diary_pre_fatigue_v1.sql, drafts/training_management_039.sql の rest は時間0・距離0/NULL・強度NULL。drafts/training_diary_scores.sql の detail は非空必須。新API・DB変更なし、既存行を変更しない。実βDBに対する新規権限試験・実データ操作なし。実Auth/実機未検証。
検証：tests/beta219_rest_diary_browser.py、Chrome131 baseline、Chrome131/WPE WebKit26.5 candidate 320px125%（すべて合成Auth/REST）。正の時間・距離・強度・種別の保持と拒否、空欄の休養記録、感想保持、通常セッション、通信断の同ID再試行、親read-only。β168/181/182/195/218 Chrome回帰、training_load.cjs、JS構文。
