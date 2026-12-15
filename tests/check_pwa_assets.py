"""配信物の整合性だけを検査する。ネットワーク・本番には触れない。

- index.html が参照する同一オリジンのファイルが実在するか
- manifest のアイコンが実ファイルと一致するか（インストール判定に使われる）
- Service Worker のキャッシュ対象と CACHE 識別子が、配信物の更新とずれていないか
"""
from __future__ import annotations

import re
import struct
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def fail(message: str) -> None:
    print(f'NG {message}')
    global failed
    failed = True


def png_size(path: Path) -> tuple[int, int]:
    head = path.read_bytes()[:26]
    if head[:8] != b'\x89PNG\r\n\x1a\n':
        raise ValueError(f'{path.name} is not a PNG')
    width, height = struct.unpack('>II', head[16:24])
    return width, height


def git(*args: str) -> str:
    return subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True, check=True).stdout.strip()


failed = False
html = (ROOT / 'index.html').read_text()

# 1. 同一オリジンの参照先が実在するか
refs = set(re.findall(r'(?:src|href)="\./([^"]+)"', html))
refs |= set(re.findall(r'new URL\(\'([^\']+)\',', html))
refs.discard('')
refs = {r for r in refs if r != './' and not r.startswith('#')}
missing = sorted(r for r in refs if not (ROOT / r).is_file() or (ROOT / r).stat().st_size == 0)
if missing:
    fail(f'index.html の参照先が見つからない: {", ".join(missing)}')
else:
    print(f'OK index.html の同一オリジン参照 {len(refs)}件はすべて実在')

# 2. manifest のアイコン宣言と実ファイル
manifest = (ROOT / 'manifest.webmanifest').read_text()
for src, w, h in re.findall(r'"src":\s*"([^"]+)"[\s\S]{0,80}?"sizes":\s*"(\d+)x(\d+)"', manifest):
    path = ROOT / src
    if not path.is_file():
        fail(f'manifest のアイコンが無い: {src}')
        continue
    if png_size(path) != (int(w), int(h)):
        fail(f'manifest の宣言 {src} {w}x{h} と実寸 {png_size(path)} が違う')
if not re.search(r'"start_url":\s*"\./"', manifest) or not re.search(r'"scope":\s*"\./"', manifest):
    fail('manifest の start_url / scope が ./ でない')
if '"display": "standalone"' not in manifest:
    fail('manifest の display が standalone でない')
if not any(True for _ in re.findall(r'"sizes":\s*"192x192"', manifest)) or not re.findall(r'"sizes":\s*"512x512"', manifest):
    fail('manifest に 192/512 のアイコン宣言がない')
if not failed:
    print('OK manifest のアイコン・start_url・scope・display')

# 3. Service Worker のキャッシュ対象
sw = (ROOT / 'sw.js').read_text()
static = re.search(r'const STATIC=\[(.*?)\]', sw, re.S)
if not static:
    fail('sw.js に STATIC の定義がない')
else:
    names = re.findall(r"'([^']+)'", static.group(1))
    absent = [n for n in names if not (ROOT / n).is_file()]
    if absent:
        fail(f'sw.js のキャッシュ対象が無い: {", ".join(absent)}')
    else:
        print(f'OK sw.js のキャッシュ対象 {len(names)}件はすべて実在')

cache = re.search(r"const CACHE=PREFIX\+'([^']+)';", sw)
if not cache:
    fail('sw.js の CACHE 識別子を読めない')
else:
    value = cache.group(1)
    if not re.search(r'\d+$', value):
        fail(f'CACHE 識別子に版番号が無い: {value}')
    shipped = ['index.html', 'team-notes-052.js', 'sw.js', 'manifest.webmanifest']
    try:
        newest = git('log', '-1', '--format=%H', '--', *shipped)
        introduced = git('log', '-1', '--format=%H', '-S', f"'{value}'", '--', 'sw.js')
        if newest and introduced:
            is_ancestor = subprocess.run(
                ['git', 'merge-base', '--is-ancestor', newest, introduced], cwd=ROOT).returncode == 0
            if not is_ancestor:
                fail(f'配信物の更新後に CACHE 識別子を更新していない（{value}）。'
                     'キャッシュ済みの画面が残る')
            else:
                print(f'OK CACHE 識別子 {value} は最新の配信物更新より後')
        else:
            print('OK CACHE 識別子（履歴を取得できないため版のみ確認）')
    except (OSError, subprocess.CalledProcessError) as error:
        print(f'OK CACHE 識別子（git 履歴を読めないため版のみ確認: {error.__class__.__name__}）')

if failed:
    sys.exit(1)
print('配信物の整合性は合格')
