import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

SCRIPT = Path(__file__).with_name('pot2po.py')


class PotToPoCliTests(unittest.TestCase):
    def test_optional_translation_catalog(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pot, po, hints = [root / name for name in ('app.pot', 'ay.po', 'es.po')]
            pot.write_text('msgid "Hello"\nmsgstr ""\n', encoding='utf-8')
            po.write_text('msgid "Hello"\nmsgstr ""\n', encoding='utf-8')
            hints.write_text('msgid "Hello"\nmsgstr "Hola"\n', encoding='utf-8')
            for extra in ([], [str(hints)], ['--trans', str(hints)]):
                with self.subTest(arguments=extra):
                    result = subprocess.run(
                        [sys.executable, str(SCRIPT), str(pot), str(po)] + extra,
                        capture_output=True, text=True,
                    )
                    self.assertEqual(result.returncode, 0, result.stderr)
                    output = Path(str(po) + '_').read_text(encoding='utf-8')
                    self.assertEqual('#. TRANS: Hola' in output, bool(extra))
            result = subprocess.run(
                [sys.executable, str(SCRIPT), str(pot), str(po), str(hints), '--trans', str(hints)],
                capture_output=True, text=True,
            )
            self.assertEqual(result.returncode, 2)
            self.assertIn('not both', result.stderr)


if __name__ == '__main__':
    unittest.main()
