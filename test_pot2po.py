import tempfile
import unittest
from pathlib import Path

from pot2po import convert_pot_to_po


class PotToPoTests(unittest.TestCase):
    def test_preserves_comments_and_obsolete_references(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pot = root / "test.pot"
            po = root / "test.po"
            pot.write_text(
                'msgid ""\nmsgstr ""\nmsgid "current"\nmsgstr ""\n',
                encoding="utf-8",
            )
            po.write_text(
                "#. pre-header note\n"
                'msgid ""\n'
                'msgstr ""\n'
                "#. first obsolete note\n"
                "#. second obsolete note\n"
                "#: old.py:2\n"
                'msgid "obsolete"\n'
                'msgstr "ancien"\n',
                encoding="utf-8",
            )

            convert_pot_to_po(str(pot), str(po), "")
            result = Path(str(po) + "_").read_text(encoding="utf-8")

        self.assertIn("#. pre-header note\n", result)
        self.assertIn(
            "#: old.py:2\n"
            "#. first obsolete note\n"
            "#. second obsolete note\n"
            '#~ msgid "obsolete"\n'
            '#~ msgstr "ancien"\n\n',
            result,
        )


if __name__ == "__main__":
    unittest.main()
