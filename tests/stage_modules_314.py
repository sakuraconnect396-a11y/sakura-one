"""Ensure a version change cannot silently omit live role-specific modules."""
from pathlib import Path
import sys
import subprocess
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from stage_v1_rc240 import check_local_modules, check_runtime_assets


class ModuleChecks(unittest.TestCase):
    def test_315_device_push(self):
        from stage_external_315 import check_device_push_deferred
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            page = root/'index.html'
            html = ('<div id="notices48"></div><button id="chatUnreadHomeV1"></button>'
                    'extra.prepend(notices);onUnreadChange:refreshChatUnreadV1;clearDeviceNotices48(revision);'
                    'subscription.unsubscribe()')
            page.write_text(html)
            check_device_push_deferred(root)
            for filename, code in [('sw.js', "self.addEventListener('push', fn)"),
                                   ('sw.js', 'registration.showNotification(title)'),
                                   ('chat.mjs', 'pushManager.subscribe(options)'),
                                   ('chat-push-settings-216.mjs', ''),
                                   ('dialog.js', 'Notification.requestPermission()'),
                                   ('send.js', "request('/rest/v1/rpc/chat_push_sender_state_v1')")]:
                with self.subTest(code=code):
                    f = root/filename
                    f.write_text(code)
                    with self.assertRaisesRegex(ValueError, 'Device Push'):
                        check_device_push_deferred(root)
                    f.unlink()
            page.write_text(html.replace('chatUnreadHomeV1','missing'))
            with self.assertRaisesRegex(ValueError, 'unread'):
                check_device_push_deferred(root)

    def test_dynamic_and_transitive(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'index.html').write_text("const fees=await import('./coach-fee-receipts-303.mjs')")
            (root/'coach-fee-receipts-175.mjs').touch()
            with self.assertRaisesRegex(ValueError, '303'):
                check_local_modules(root)
            (root/'coach-fee-receipts-303.mjs').write_text("import {read} from './roster.mjs'")
            with self.assertRaisesRegex(ValueError, 'roster'):
                check_local_modules(root)
            (root/'roster.mjs').touch()
            check_local_modules(root)

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            (root/'index.html').write_text("import './panel.js'")
            (root/'panel.js').symlink_to(root/'index.html')
            with self.assertRaises(ValueError):
                check_local_modules(root)


class RuntimeGraphChecks(unittest.TestCase):
    def test_optimized_python_cannot_skip_asset_checks(self):
        scanner = Path(__file__).resolve().parents[1]/'scripts/check_beta_public_assets_v1.py'
        with tempfile.TemporaryDirectory() as tmp:
            result = subprocess.run([sys.executable, '-O', scanner, tmp, '314', '--list'],
                                    capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn('requires Python assertions', result.stderr)

    def test_html_script_and_offline_shell_are_required(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            # Minimal synthetic beta graph, preserving the scanner's guard
            # markers. The optional rehearsal imports remain absent.
            (root/'index.html').write_text("""更新314
<script src="./team-notes-283.js?v=283"></script>
<script>
location.hostname==='127.0.0.1';
const combined=scopedChatRehearsalEnabledV1()&&document.documentElement.dataset.legacyRoomRehearsal==='enabled';
document.documentElement.dataset.betaChatV1!=='enabled';
if((!live&&!scopedChatRehearsalEnabledV1())||!token)return;
import('./chat-scoped-rehearsal-v1.mjs');
import('./drafts/chat-contact-integration-v1.mjs');
</script>""")
            (root/'manifest.webmanifest').write_text(
                '{"id":"./","start_url":"./","scope":"./","display":"standalone","icons":[]}'
            )
            (root/'sw.js').touch()
            (root/'offline.html').write_text('Offline fixture')
            (root/'team-notes-283.js').touch()
            check_runtime_assets(root)
            for name in ('offline.html','team-notes-283.js'):
                file=root/name
                data=file.read_bytes()
                file.unlink()
                with self.assertRaises(subprocess.CalledProcessError):
                    check_runtime_assets(root)
                file.write_bytes(data)


if __name__=='__main__':
    unittest.main()
