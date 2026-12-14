"""Package only fixed synthetic smartwatch fixtures, never user-supplied workouts."""
from argparse import ArgumentParser
from base64 import b64decode
import json
from pathlib import Path
from zipfile import ZIP_STORED, ZipFile, ZipInfo
from build_watch_inspector_051 import build_inspector

FIXTURES = Path(__file__).resolve().parents[1] / "tests/fixtures"
README = """SAKURA ONE：GPSウォッチ取り込みの実機確認用
これはアプリではなく、開発版の取り込み確認用ファイルです。実在する選手の情報は入っていません。

1. 生徒用・本番とは別の承認済み検証環境を使い、架空の選手でログインします。
2. ZIPを「ファイル」等で展開し、記録 → 自分の練習日誌 → GPSウォッチの記録を取り込む、から1つ選びます。
3. 選んだだけでは日誌が保存されず、以下の数値が表示されることを確認します（日付は日本時間）。
   demo.gpx：2026-12-13 00:10、1.112 km、11分
   demo.tcx：2026-12-13 00:10、2.5 km、12分
   demo.fit：2026-12-12 01:00、3.125 km、15分
4. 「日誌の入力欄に反映」を押し、練習内容に「架空の練習」と入力して保存します。再読み込み後も履歴が各1件であることを確認します。
5. 保存後、demo-gpx-original.zip、demo-tcx-original.zip、demo-fit-original.zip を内側だけ展開せずに選びます。対応するファイルを保存済みなら「登録済み」と表示され、追加されません。
6. iPhoneとAndroidは別々に、端末・OS・ブラウザ、各形式の成否を記録します。

追加確認：GPX・TCX・FITが読み込めるかだけなら、PCのブラウザで watch-check.html を開き、ファイルを選びます。ネット接続・ログインなしで確認できます。元ファイルの直後に対応するZIPを選ぶと、同じ元データか確認できます。これは日誌の登録有無ではありません。スマホのファイルプレビューでは動かない場合があります。

注意：このZIPだけでは日誌機能は開きません。生徒用テスト版・本番で検証しないでください。
"""


def package(output: Path, commit: str) -> None:
    if len(commit) != 40 or any(char not in "0123456789abcdef" for char in commit):
        raise ValueError("Use a full source commit SHA")
    fit_data = json.loads((FIXTURES / "watch_fit_051.json").read_text(encoding="utf-8"))
    xml_archives = json.loads((FIXTURES / "watch_zip_xml_051.json").read_text(encoding="utf-8"))
    files = {
        "README.txt": ("検証対象コミット: " + commit + "\n\n" + README).encode(),
        "demo.gpx": (FIXTURES / "watch_demo_051.gpx").read_bytes(),
        "demo.tcx": (FIXTURES / "watch_demo_051.tcx").read_bytes(),
        "demo.fit": b64decode(fit_data["run"], validate=True),
        "demo-gpx-original.zip": b64decode(xml_archives["gpx"], validate=True),
        "demo-tcx-original.zip": b64decode(xml_archives["tcx"], validate=True),
        "demo-fit-original.zip": b64decode(fit_data["zipDeflate"], validate=True),
    }
    files["watch-check.html"] = build_inspector(commit)
    files["FIT-LICENSE.txt"] = (FIXTURES.parents[1] / "fit-raw-reader-051.LICENSE.txt").read_bytes()
    with ZipFile(output, "x") as archive:
        for name, data in files.items():
            archive.writestr(ZipInfo(name), data, compress_type=ZIP_STORED)


if __name__ == "__main__":
    args = ArgumentParser(description=__doc__)
    args.add_argument("output", type=Path)
    args.add_argument("--commit", required=True, help="full SHA of the source tested")
    options = args.parse_args()
    package(options.output, options.commit)
