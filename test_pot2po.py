import tempfile
import unittest
from pathlib import Path

import pot2po
from pot2po import convert_pot_to_po

POT_HEADER = (
    'msgid ""\n'
    'msgstr ""\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    "\n"
)

PO_HEADER = (
    'msgid ""\n'
    'msgstr ""\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    '"Language: es\\n"\n'
    "\n"
)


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


class ReferenceLinesTests(unittest.TestCase):
    """A reference belongs to the entry under it, not to the header."""

    def test_first_entry_does_not_repeat_its_reference(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pot = root / "messages.pot"
            po = root / "es.po"
            pot.write_text(
                POT_HEADER + '#: src/a.js:1\nmsgid "Save"\nmsgstr ""\n',
                encoding="utf-8",
            )
            po.write_text(
                PO_HEADER + '#: src/a.js:1\nmsgid "Save"\nmsgstr "Guardar"\n',
                encoding="utf-8",
            )

            pot2po.convert_pot_to_po(str(pot), str(po), "")

            output = (root / "es.po_").read_text(encoding="utf-8")
            self.assertEqual(output.count("#: src/a.js:1"), 1, output)
            self.assertIn('msgid "Save"\nmsgstr "Guardar"', output)


class EntryCommentTests(unittest.TestCase):
    """Translator comments and review flags stay with the entry they describe."""

    def convert(self, pot_text, po_text):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pot = root / "messages.pot"
            po = root / "es.po"
            pot.write_text(pot_text, encoding="utf-8")
            po.write_text(po_text, encoding="utf-8")

            convert_pot_to_po(str(pot), str(po), "")

            return (root / "es.po_").read_text(encoding="utf-8")

    def test_keeps_a_translator_comment_and_its_flags_on_the_entry(self):
        pot = (
            POT_HEADER
            + '#: js/a.js:1\nmsgid "First"\nmsgstr ""\n\n'
            + '#: js/b.js:2\nmsgid "Second"\nmsgstr ""\n'
        )
        po = (
            PO_HEADER
            + '#: js/a.js:1\nmsgid "First"\nmsgstr "Primero"\n\n'
            + '# nota del traductor\n'
            + '#, fuzzy\n'
            + '#| msgid "Second old"\n'
            + '#: js/b.js:2\nmsgid "Second"\nmsgstr "Segundo"\n'
        )

        output = self.convert(pot, po)

        self.assertIn(
            '# nota del traductor\n'
            '#, fuzzy\n'
            '#| msgid "Second old"\n'
            'msgid "Second"\n'
            'msgstr "Segundo"',
            output,
        )

    def test_a_comment_stays_with_its_own_entry(self):
        pot = (
            POT_HEADER
            + '#: js/a.js:1\nmsgid "First"\nmsgstr ""\n\n'
            + '#: js/b.js:2\nmsgid "Second"\nmsgstr ""\n'
        )
        po = (
            PO_HEADER
            + '#: js/a.js:1\nmsgid "First"\nmsgstr "Primero"\n\n'
            + '# nota del traductor\n'
            + '#: js/b.js:2\nmsgid "Second"\nmsgstr "Segundo"\n'
        )

        output = self.convert(pot, po)

        self.assertEqual(output.count("# nota del traductor"), 1)
        first = output.index('msgid "First"')
        comment = output.index("# nota del traductor")
        self.assertGreater(comment, first, output)

    def test_a_translated_entry_without_comments_gains_none(self):
        pot = POT_HEADER + '#: js/a.js:1\nmsgid "First"\nmsgstr ""\n'
        po = PO_HEADER + '#: js/a.js:1\nmsgid "First"\nmsgstr "Primero"\n'

        output = self.convert(pot, po)

        self.assertIn('msgid "First"\nmsgstr "Primero"', output)
        self.assertNotIn("#,", output)
