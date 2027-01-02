# 315正式候補：独立ブラウザ検証（2027-01-01 JST）

## 結果と対象

- Codex #125 の b7fab98e59181743c9e032f8ca24d22484e57f16 のコード・テストを使用。09:20に確認した後続34bde8e6fd511d048a27ff0b01ae9377b6983657との差分は .github/workflows/rc315-browser.yml のみで、候補生成コード・テストは同一。
- 公開314のハッシュ固定48静的資産から隔離生成した51資産の候補に対し、元の3ブラウザスイートを変更せず実行。候補 index SHA256 a52a16dfa4b6d296d1666f2e89f9798d31aab19f314825d610d8904f20a8d5a0、SW 1d80deef335c4c81127d93c9ba84cf8b70b75c88a638fca17ae60f688749cb22、全資産 digest 95f211ad5f72cce80ca29723592c6a46d9fd39fa85f3fe82902d0a51e4e10d72。
- Chromium / WebKit 両方で3スイート、合計6プロセス終了0。Playwright 1.62.0、Chromium headless 156.0.8078.159。CI指定1.56.0の同一ランナーではない。
  1. beta132_coach_diary_review_browser.py 各3：コーチ本人日誌の作成禁止、対象日誌IDで訂正、任意コメント、疲労・所属・ログアウト、選手/保護者それぞれの表示範囲。
  2. joint_family_269_browser.py 各2：登録曜日外の対象合同練習、選手/保護者の欠席・振替希望導線、次週・兄弟切替。合成の欠席1書込み/役で実サービス書込みなし。
  3. external_scoped_coach_315_browser.py 各10（scoped/mixed/coach/athlete/parent × 320px125%/390px200%）。scoped/mixed各4合計のPASS出力、非担当の6ケースはassert確認後return。担当拠点日誌/競技記録・指導、他拠点非表示、予定/出欠/メニューの再確認、担当切替/遅延結果/失効/ログアウト。
- Chromiumの3番にPlaywrightのpending route teardown warningが1件出たが、全assert通過・終了0。警告自体解消とはしない。
- テストは route intercept と service_workers=block、OSネットワーク名前空間隔離（ルートなし、loのみ、終了時送受信とも0）。架空データのみ。実DB、実メール、本人アカウント、実端末、正式公開への操作なし。

## 旧CIの停止理由と安全な資産再現

b7fab98のCandidate 315 isolated browser checks は、ブラウザ到達前に静的資産取得で「Redirect outside static asset paths refused」終了。公開静的データのみを対象に同commitの取得ロジックを読み取り再現し、個別パスを記録すると、checkoutと未一致の23資産のうち22件は固定ハッシュ一致、offline.htmlだけ /offline への同一オリジンリダイレクトを拒否していた。これは旧CI停止点であり、日誌/権限機能の不合格を意味しない。許可境界を緩めたりリダイレクト先を追跡したりしない。

旧からの固定資産取得手順で、offline.htmlの代わりにハッシュ照合済み314 sw.jsの埋込OFFLINE_HTML JSON文字列を復元できる。名前が固定された資産表と完全一致する時だけ採用する。例（既に sw.js を固定表と照合済み、rootは隔離入力dir）:

```python
import hashlib, json, re
from pathlib import Path
root = Path("input314")
expected = "34e0666bccce9441028372a467f7fcff85b7e591d4211f34b17772e5e6566cc8"
assert hashlib.sha256((root/"sw.js").read_bytes()).hexdigest() == "47e897aa6075d1b0065a2d91d04fce280911f4db6e8a7eed88efd3fc2615b579"
m = re.search(r'const OFFLINE_HTML\s*=\s*("(?:\\.|[^"\\])*")\s*;', (root/"sw.js").read_text())
assert m
data = json.loads(m[1]).encode()
assert hashlib.sha256(data).hexdigest() == expected
(root/"offline.html").write_bytes(data)
```

全48資産のSHAを照合し、`scripts/stage_external_315.py` で別ディレクトリへ生成、上記51資産digestと一致したものだけ採用。テストはネットワークを切った環境で各engineの上記3スイートを実行。取得元の静的公開資産以外にログインや資格情報は不要。実ブラウザ試験の新規成果は上記3 suites、同じdigestの以前のPush/Auth試験を今回の新規結果として再計上しない。

最新34bde8eではCIが固定moduleのisolated browser checkに変更され、9:20時点でそのジョブは成功。全315画面試験とは別物なので、今回の独立全候補試験を補足根拠にする。正式候補自体を編集しておらず、CI設定の変更やマージはCodex担当。本人のPC/パスワード操作追加不要。実移行・実Auth・実機等の既存残確認を代替せず、新しい正式版条件は設けない。独立UX #124 の実装数は64のまま。
