"""Ensure a version change cannot silently omit live role-specific modules."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/'scripts'))
from stage_v1_rc240 import check_local_modules


class ModuleChecks(unittest.TestCase):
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


if __name__=='__main__':
    unittest.main()
