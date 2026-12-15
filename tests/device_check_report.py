"""実機チェックの記入用の表と、返ってきた結果の集計。

  python3 tests/device_check_report.py --template   # 記入用の表を出力
  python3 tests/device_check_report.py results.md   # 結果を集計（表でも1行でも可）

結果の書式は自由。表の行（| 12 | ... | iPhone | NG | メモ |）でも、
`12 NG iPhone15 iOS18 月謝が見えない` のような1行でも読める。
番号と結果（OK / NG / 未確認 / 未実施）があれば足りる。
NG があれば終了値1で、修正の当たり先と、既存の自動テストの場所を出す。
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CHECKLIST = ROOT / 'docs/v1-device-checklist.md'

# 章番号 -> 修正の当たり先と、既存の自動テスト
AREAS = {
    1: ('ログイン・ログアウト', 'index.html（認証モジュール）', 'tests/reflection-052/auth-cleanup.mjs, membership-race.mjs'),
    2: ('招待', 'drafts/invite_expiry_v1.sql, index.html（招待UI）', 'tests/invite_concurrency_v1.py, tests/reflection-052/invite-identity.mjs'),
    3: ('権限', 'drafts/*.sql（RLS/RPC）, index.html（画面の出し分け）', 'tests/reflection-052/makeup-coach.mjs, poll-pending.mjs, note-pending.mjs, chat-pending.mjs'),
    4: ('兄弟の切り替え', 'index.html（保護者の画面状態）', 'tests/reflection-052/parent-fees.mjs'),
    5: ('練習・日誌・出欠・振替', 'index.html（日誌・出欠）, drafts/makeup_*', 'tests/diary_checks.sql, tests/makeup_concurrency_v1.py'),
    6: ('月謝', 'drafts/fee_confirmation_guard_052.sql', 'tests/fee_concurrency_v1.py, tests/recovery_v1_fee_access.sql'),
    7: ('大会・記録・ランキング', 'drafts/shared_distance_ranking.sql, protect_historical_competition_rankings.sql', 'tests/ranking_checks.sql'),
    8: ('チャット・投票・ノート', 'team-notes-052.js, drafts/team_messages_052.sql, team_polls_052.sql, team_notes_052.sql', 'tests/poll_concurrency_v1.py, tests/reflection-052/*-pending.mjs'),
    9: ('アルバム・通知', 'sw.js, drafts/legacy_push_guard_v1.sql', 'tests/recovery_v1_album_consent.sql, tests/push_concurrency_v1.py'),
    10: ('ホーム画面・オフライン', 'sw.js, manifest.webmanifest, index.html', 'tests/reflection-052/offline-root.mjs, tests/check_pwa_assets.py'),
}

STATUS_WORDS = {'ok': 'OK', 'o': 'OK', '○': 'OK', 'ng': 'NG', 'x': 'NG', '×': 'NG',
                '未確認': '未確認', '未実施': '未実施', 'unchecked': '未確認'}


def sections() -> tuple[dict[int, str], dict[int, tuple[int, str]]]:
    """チェックリストから章と項目を読む。"""
    headings: dict[int, str] = {}
    items: dict[int, tuple[int, str]] = {}
    current = 0
    for line in CHECKLIST.read_text().splitlines():
        # チェック項目は「記録シート」より前だけ。後ろは手順書の番号付きリスト。
        if line.strip().startswith('## 記録シート'):
            break
        head = re.match(r'^## (\d+)\. (.+?)（', line.strip())
        if head:
            current = int(head.group(1))
            headings[current] = head.group(2)
            continue
        item = re.match(r'^(\d+)\. (.+)$', line.strip())
        if item and current:
            items[int(item.group(1))] = (current, item.group(2))
    return headings, items


def template() -> str:
    headings, items = sections()
    out = ['# 実機チェック結果（記入用）', '',
           '使った端末（機種・OS版）と、確認した版を先に書いてください。',
           '', '- 端末: iPhone ______／Android ______', '- アプリの版・候補SHA: ______', '- 実施日時（JST）: ______', '']
    current = 0
    for number in sorted(items):
        section, text = items[number]
        if section != current:
            current = section
            if len(out) > 8 and out[-1] != '':
                out.append('')
            out.append(f'## {section}. {headings.get(section, "")}')
            out.append('')
            out.append('| # | 項目 | 端末 | 結果 | メモ |')
            out.append('| --- | --- | --- | --- | --- |')
        out.append(f'| {number} | {text} |  |  |  |')
    out.append('')
    out.append('結果は OK / NG / 未確認 のいずれかで記入。NG は操作と画面の状態をメモに。')
    return '\n'.join(out)


def parse(text: str) -> tuple[dict[int, tuple[str, str, str]], dict[int, str]]:
    headings, items = sections()
    found: dict[int, tuple[str, str, str]] = {}
    for raw in text.splitlines():
        line = raw.strip()
        if not line or line.startswith('#') or line.startswith('- ') or set(line) <= set('| -'):
            continue
        cells = [c.strip() for c in line.strip('|').split('|')] if line.startswith('|') else None
        if cells and len(cells) >= 5 and cells[0].isdigit():
            number, _, device, status, memo = cells[0], cells[1], cells[2], cells[3], ' | '.join(cells[4:])
            status = STATUS_WORDS.get(status.lower(), status)
            if number.isdigit() and status in set(STATUS_WORDS.values()):
                found[int(number)] = (device, status, memo)
            continue
        loose = re.match(r'^(?:#)?(\d{1,2})\s*[|:：]?\s*(OK|NG|未確認|未実施|○|×)\b\s*(.*)$', line, re.I)
        if loose:
            number = int(loose.group(1))
            status = STATUS_WORDS.get(loose.group(2).lower(), loose.group(2))
            rest = loose.group(3).strip()
            found[number] = ('', status, rest)
    return found, {n: items[n][1] for n in items}


def report(text: str) -> int:
    headings, items = sections()
    found, texts = parse(text)
    counts = {'OK': 0, 'NG': 0, '未確認': 0, '未実施': 0}
    for _, status, _ in found.values():
        counts[status] = counts.get(status, 0) + 1
    unchecked = [n for n in sorted(items) if n not in found]
    print(f'記入済み {len(found)} / {len(items)} 項目')
    print(f"OK {counts['OK']}  NG {counts['NG']}  未確認 {counts['未確認']}  未実施 {counts['未実施']}  未記入 {len(unchecked)}")
    failures = [(n, *v) for n, v in sorted(found.items()) if v[1] == 'NG']
    if failures:
        print('\nNG（修正の当たり先）')
        by_area: dict[int, list[tuple[int, str, str, str]]] = {}
        for number, device, _, memo in failures:
            by_area.setdefault(items[number][0], []).append((number, device, memo, texts[number]))
        for section in sorted(by_area):
            name, code, tests = AREAS.get(section, ('', '', ''))
            print(f'\n[{section}. {name}]')
            for number, device, memo, text in by_area[section]:
                print(f'  #{number} {text}｜端末 {device or "-"}｜{memo or "メモなし"}')
            print(f'  当たり先: {code}')
            print(f'  既存の自動テスト: {tests}')
    if unchecked:
        print('\n未記入: ' + ', '.join(f'#{n}' for n in unchecked))
    return 1 if failures else 0


if __name__ == '__main__':
    if len(sys.argv) == 1 or sys.argv[1] in ('-h', '--help'):
        print(__doc__)
        sys.exit(2)
    if sys.argv[1] == '--template':
        print(template())
        sys.exit(0)
    path = Path(sys.argv[1])
    sys.exit(report(path.read_text() if path.exists() else sys.stdin.read()))
