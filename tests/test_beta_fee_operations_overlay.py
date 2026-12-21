"""Test the surgical offline beta upgrade; no network and no beta data."""
from pathlib import Path
from tempfile import TemporaryDirectory
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
import overlay_beta_fee_operations_v1 as tool


class FeeOverlayTest(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.html = self.root / "index.html"
        self.worker = self.root / "sw.js"
        repo = (tool.ROOT / "index.html").read_text(encoding="utf-8")
        new_hook = tool.block(repo, tool.HOOK, tool.NEXT)
        old_hook = new_hook.split(tool.MARKER, 1)[0] + tool.MARKER + tool.BOUNDARY + "\n};\n"
        self.original = ("β版 0.52\n" + tool.OLD_TITLE + "\n<script>\n"
            + "const rawPagesPreviewV1=false;\nconst base='" + tool.BETA + "';\nconst key='fixture';\n"
            + "const independentCodexCalendarV37='keep byte-for-byte';\n" + old_hook + tool.NEXT
            + "()=>{};\n</script>\n")
        self.sw_text = 'const CACHE = "sakura-052-offline-123456789abc";\n// keep exact\n'
        self.html.write_text(self.original, encoding="utf-8")
        self.worker.write_text(self.sw_text, encoding="utf-8")
        (self.root / tool.REQUIRED[0]).write_bytes(b"existing coach fee logic")
        (self.root / tool.REQUIRED[1]).write_bytes((tool.ROOT / tool.REQUIRED[1]).read_bytes())
        (self.root / "calendar.mjs").write_bytes(b"unrelated asset")
        self.reviewed_modules = [tool.digest((self.root / name).read_bytes()) for name in tool.REQUIRED]

    def snapshot(self):
        return {p.name:p.read_bytes() for p in self.root.iterdir()}

    def upgrade(self, **overrides):
        args = dict(index_sha256=tool.digest(self.html.read_bytes()), worker_sha256=tool.digest(self.worker.read_bytes()),
                    sibling_sha256=self.reviewed_modules[0], parent_sha256=self.reviewed_modules[1])
        tool.upgrade(self.root, **(args | overrides))

    def test_only_new_fee_modules_index_hook_title_and_cache_change(self):
        original = self.snapshot()
        self.upgrade()
        updated = self.snapshot()
        self.assertEqual(set(updated) - set(original), set(tool.MODULES))
        self.assertEqual({k for k in original if original[k] != updated[k]}, {"index.html","sw.js"})
        rendered = updated["index.html"].decode()
        hook = tool.block(rendered, tool.HOOK, tool.NEXT)
        old_hook = tool.block(self.original, tool.HOOK, tool.NEXT)
        self.assertEqual(rendered.replace(hook, old_hook).replace(tool.NEW_TITLE, tool.OLD_TITLE), self.original)
        self.assertEqual(tool.CACHE.sub("xxxxx", updated["sw.js"].decode()),tool.CACHE.sub("xxxxx", self.sw_text))
        for name in tool.MODULES:
            self.assertIn("import('./" + name + "')", hook)
            self.assertEqual(updated[name], (tool.ROOT / name).read_bytes())

    def test_drift_does_not_write(self):
        for args in (dict(index_sha256="old"), dict(worker_sha256="old")):
            before = self.snapshot()
            with self.assertRaisesRegex(ValueError, "changed since review"):
                self.upgrade(**args)
            self.assertEqual(before, self.snapshot())

    def test_mixed_fee_module_version_is_refused_even_when_html_and_worker_match(self):
        for module in tool.REQUIRED:
            with self.subTest(module=module):
                path = self.root / module
                original = path.read_bytes()
                path.write_bytes(b"same filename, different component version")
                before = self.snapshot()
                with self.assertRaisesRegex(ValueError, "changed since review: " + module):
                    self.upgrade()
                self.assertEqual(before, self.snapshot())
                path.write_bytes(original)

    def test_only_recognized_parent_wording_can_be_replaced(self):
        parent = self.root / tool.REQUIRED[1]
        candidate = (tool.ROOT / tool.REQUIRED[1]).read_bytes()
        previous = tool.parent_previous_copy(candidate.decode()).encode()
        parent.write_bytes(previous + b"// unrelated revision")
        before = self.snapshot()
        with self.assertRaisesRegex(ValueError, "unrelated changes"):
            self.upgrade(parent_sha256=tool.digest(parent.read_bytes()))
        self.assertEqual(before, self.snapshot())
        parent.write_bytes(previous)
        self.upgrade(parent_sha256=tool.digest(previous))
        self.assertEqual(candidate, parent.read_bytes())

    def test_wrong_host_changed_hook_or_partial_integration_refused(self):
        for old, new in ((tool.BETA, "https://production.example.invalid"),
                         (tool.MARKER, "// incompatible fee hook\n"),
                         (tool.OLD_TITLE, "another title")):
            self.html.write_text(self.original.replace(old,new), encoding="utf-8")
            before = self.snapshot()
            with self.assertRaises(ValueError):
                self.upgrade()
            self.assertEqual(before, self.snapshot())
        self.html.write_text(self.original, encoding="utf-8")
        (self.root / tool.MODULES[0]).touch()
        before = self.snapshot()
        with self.assertRaises(ValueError):
            self.upgrade()
        self.assertEqual(before, self.snapshot())


if __name__ == "__main__":
    unittest.main()
