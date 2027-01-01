"""Local review only. Keep #122's complete asset graph under the four overlays."""
from hashlib import sha256
import os
from pathlib import Path
import re
import shutil
import sys
import tempfile

import prepare_external_manager_315 as manager
import prepare_scoped_coach_315 as scoped
import prepare_scoped_makeup_315 as makeup
import prepare_coach_invites_315 as invites
from stage_v1_rc240 import stage, check_runtime_assets, check_local_modules


def defer_device_push(candidate):
    """Remove device delivery from the reviewed beta overlay, retaining in-app chat."""
    page = candidate / 'index.html'
    html = page.read_text()
    worker = candidate / 'sw.js'
    sw = worker.read_text()
    if sha256(page.read_bytes()).hexdigest() != '686d730826b0f83dbd5b8c5478e20172dbe32d704952a2d55f862ba37766d1cf':
        raise ValueError('Review the 315 overlay before changing Push integration')

    def replace(old, new=''):
        nonlocal html
        if html.count(old) != 1:
            raise ValueError('Unexpected 315 anchor: ' + old[:40])
        html = html.replace(old, new)

    def remove_until(start, end):
        pos = html.index(start)
        replace(html[pos:html.index(end, pos)])

    replace('β版 0.52（更新314）', 'β版 0.52（更新315）')
    replace('はじめに：ホーム画面への追加・通知設定', 'はじめに：ホーム画面への追加')
    remove_until('<p>チャットの新着通知は任意です。', '</details>')
    remove_until('<details id="chatPushPanelV1"', '<h2>最新の練習メニュー')
    remove_until("$('firstPush215').onclick=", 'function showHome45(')
    remove_until(" const push=$('chatPushPanelV1');", ' noticeJump.hidden=true;')
    replace('extra.prepend(notices,push);', 'extra.prepend(notices);')
    remove_until(' let onConfirmed=null;', ' // Read the most recent intent')
    replace(',onConfirmed});', '});')
    remove_until('let chatPushMountGenerationV1=', '// Cold starts and notification taps')
    replace('closeChatPushV1();chatPushDeviceV1=null;', '')
    remove_until('  if(chatPushDeviceV1){', "  const remote=request('/auth/v1/logout")
    # Keep the existing scoped getNotifications/unsubscribe cleanup on logout.
    page.write_text(html)
    start = sw.index('// Candidate fragment applied only to the beta origin')
    end = sw.index("self.addEventListener('notificationclick'", start)
    worker.write_text(sw[:start] + '// 315: device Push deferred. Handle old notification clicks only.\n' + sw[end:])
    for name in ('chat-push-settings-216.mjs', 'chat-push-sender-setup-v1.mjs',
                 'chat-push-sender-trigger-v1.mjs'):
        (candidate / name).unlink()


def check_device_push_deferred(directory):
    page = (directory / 'index.html').read_text()
    required = ('extra.prepend(notices);', 'onUnreadChange:refreshChatUnreadV1', 'id="chatUnreadHomeV1"',
                'id="notices48"', 'clearDeviceNotices48(revision)', 'subscription.unsubscribe()')
    if not all(anchor in page for anchor in required):
        raise ValueError('Missing 315 unread UI or logout cleanup')
    forbidden = re.compile(
        r"""chat-push-.*?\.mjs|chat_push_|showNotification\s*\(|requestPermission\s*\("""
        r"""|pushManager\s*\??\.\s*subscribe\s*\(|addEventListener\s*\(\s*['"]push['"]"""
        r"""|id=['"](?:chatPushPanelV1|firstPush215)['"]""")
    for file in directory.iterdir():
        if file.suffix in ('.js', '.mjs', '.html') and (
                file.name.startswith('chat-push-') or forbidden.search(file.read_text())):
            raise ValueError('Device Push still present: ' + file.name)


def assemble(snapshot, output):
    if output.exists() or output.is_symlink():
        raise FileExistsError(output)
    with tempfile.TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / 'candidate'
        stage(snapshot, candidate, version=314)
        source = candidate / 'index.html'
        for overlay in (manager, scoped, makeup, invites):
            folder = Path(tmp) / overlay.__name__
            overlay.patch(source, folder)
            for asset in folder.iterdir():
                shutil.copyfile(asset, candidate / asset.name)
        defer_device_push(candidate)
        check_device_push_deferred(candidate)
        check_local_modules(candidate)
        check_runtime_assets(candidate, version=315)
        os.rename(candidate, output)


if __name__ == '__main__':
    assemble(*map(Path, sys.argv[1:]))
