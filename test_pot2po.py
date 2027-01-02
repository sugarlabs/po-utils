
import os
import shutil
import subprocess
import sys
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


class QuotesEscapedTwiceTests(unittest.TestCase):
    r"""A quote written as \\" ends the string, so gettext rejects the file."""

    POT = POT_HEADER + '#: js/a.js:1\nmsgid "Delete \\"<b></b>\\"?"\nmsgstr ""\n\n'
    OLD_COPY = (
        '#: js/a.js:9\n'
        '#~ msgid "Delete \\\\"<b></b>\\\\"?"\n'
        '#~ msgstr "\\\\"<b></b>\\\\" eliminar"\n\n'
    )

    def refresh(self, entries, pot=POT):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "messages.pot").write_text(pot, encoding="utf-8")
            (root / "es.po").write_text(PO_HEADER + entries, encoding="utf-8")

            convert_pot_to_po(str(root / "messages.pot"), str(root / "es.po"), "")

            output = (root / "es.po_").read_text(encoding="utf-8")
            self.assertTrue(output.startswith(PO_HEADER), output)
            return output[len(PO_HEADER):]

    def test_the_translation_goes_back_to_its_message(self):
        self.assertEqual(
            self.refresh(self.POT[len(POT_HEADER):] + self.OLD_COPY),
            '#: js/a.js:1\nmsgid "Delete \\"<b></b>\\"?"\n'
            'msgstr "\\"<b></b>\\" eliminar"\n\n',
        )

    def test_a_translation_in_use_is_kept(self):
        entry = (
            '#: js/a.js:1\nmsgid "Delete \\"<b></b>\\"?"\n'
            'msgstr "Borrar \\"<b></b>\\"?"\n\n'
        )

        self.assertEqual(self.refresh(entry + self.OLD_COPY), entry)

    def test_a_message_that_is_no_longer_used_stays_obsolete(self):
        self.assertEqual(
            self.refresh(self.OLD_COPY, POT_HEADER),
            '#: js/a.js:9\n#~ msgid "Delete \\"<b></b>\\"?"\n'
            '#~ msgstr "\\"<b></b>\\" eliminar"\n\n',
        )

    def test_a_message_that_ends_with_a_backslash_is_unchanged(self):
        entry = 'msgid "Use \\\\"\nmsgstr "Usa \\\\"\n\n'

        self.assertEqual(self.refresh(entry, POT_HEADER + entry), entry)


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


class HeaderCommentTests(unittest.TestCase):
    """Comments about the file stay above the header, and only there."""

    COMMENTS = "# Spanish translation for Music Blocks\n# Ana Ruiz, 2026\n#, fuzzy\n"
    POT = (
        POT_HEADER
        + '#: js/a.js:1\nmsgid "First"\nmsgstr ""\n\n'
        + '#: js/b.js:2\nmsgid "Second"\nmsgstr ""\n\n'
    )
    ENTRIES = (
        '#: js/a.js:1\nmsgid "First"\nmsgstr "Primero"\n\n'
        '#: js/b.js:2\nmsgid "Second"\nmsgstr "Segundo"\n\n'
    )

    def refresh(self, po_text):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            pot = root / "messages.pot"
            po = root / "es.po"
            pot.write_text(self.POT, encoding="utf-8")
            po.write_text(po_text, encoding="utf-8")

            convert_pot_to_po(str(pot), str(po), "")

            return (root / "es.po_").read_text(encoding="utf-8")

    def test_refreshing_keeps_the_comments_above_the_header(self):
        po = self.COMMENTS + PO_HEADER + self.ENTRIES

        once = self.refresh(po)

        self.assertEqual(once, po)
        self.assertEqual(self.refresh(once), po)

    def test_comments_left_inside_the_header_are_moved_back_up(self):
        start = 'msgid ""\nmsgstr ""\n'
        po = start + self.COMMENTS + PO_HEADER[len(start):] + self.ENTRIES

        self.assertEqual(self.refresh(po), self.COMMENTS + PO_HEADER + self.ENTRIES)

    def test_a_comment_on_the_first_entry_is_not_copied_to_the_header(self):
        po = PO_HEADER + "# nota del traductor\n#, fuzzy\n" + self.ENTRIES

        output = self.refresh(po)

        self.assertTrue(output.startswith(PO_HEADER), output)
        self.assertEqual(output.count("# nota del traductor"), 1, output)
        self.assertIn('# nota del traductor\n#, fuzzy\nmsgid "First"\n', output)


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


class OuterSpaceTests(unittest.TestCase):
    """A message that gains or loses an outer space keeps its translation."""

    def refresh(self, pot_entries, po_entries):
        with tempfile.TemporaryDirectory() as directory:
            pot = Path(directory) / "messages.pot"
            po = Path(directory) / "es.po"
            pot.write_text(POT_HEADER + pot_entries, encoding="utf-8")
            po.write_text(PO_HEADER + po_entries, encoding="utf-8")
            convert_pot_to_po(str(pot), str(po), "")
            return Path(str(po) + "_").read_text(encoding="utf-8")

    def test_the_translation_gets_the_new_outer_spaces(self):
        output = self.refresh(
            'msgid "Shared with: "\nmsgstr ""\n\n'
            'msgid " Choose file"\nmsgstr ""\n\n'
            'msgid "Note:"\nmsgstr ""\n',
            'msgid "Shared with:"\nmsgstr "Compartido con:"\n\n'
            'msgid "Choose file"\nmsgstr "Elegir archivo"\n\n'
            'msgid "Note: "\nmsgstr "Nota: "\n',
        )

        self.assertIn('msgid "Shared with: "\nmsgstr "Compartido con: "\n', output)
        self.assertIn('msgid " Choose file"\nmsgstr " Elegir archivo"\n', output)
        self.assertIn('msgid "Note:"\nmsgstr "Nota:"\n', output)

    def test_an_obsolete_translation_replaces_an_empty_one(self):
        output = self.refresh(
            'msgid "Shared with: "\nmsgstr ""\n',
            'msgid "Shared with: "\nmsgstr ""\n\n'
            '#~ msgid "Shared with:"\n#~ msgstr "Compartido con:"\n',
        )

        self.assertIn('\nmsgid "Shared with: "\nmsgstr "Compartido con: "\n', output)

    def test_an_existing_translation_is_not_replaced(self):
        output = self.refresh(
            'msgid "Note: "\nmsgstr ""\n\nmsgid "Note:"\nmsgstr ""\n',
            'msgid "Note: "\nmsgstr "Apunte: "\n\n'
            'msgid "Note:"\nmsgstr "Nota:"\n',
        )

        self.assertIn('msgid "Note: "\nmsgstr "Apunte: "\n', output)
        self.assertIn('msgid "Note:"\nmsgstr "Nota:"\n', output)

    def test_a_fuzzy_translation_stays_fuzzy(self):
        output = self.refresh(
            'msgid "Shared with: "\nmsgstr ""\n',
            '#, fuzzy\nmsgid "Shared with:"\nmsgstr "Compartido con:"\n',
        )

        self.assertIn(
            '#, fuzzy\nmsgid "Shared with: "\nmsgstr "Compartido con: "\n', output
        )

    def test_an_obsolete_fuzzy_translation_stays_fuzzy(self):
        output = self.refresh(
            'msgid "Yes"\nmsgstr ""\n\n'
            'msgid "Shared with: "\nmsgstr ""\n\n'
            'msgid "No"\nmsgstr ""\n',
            'msgid "Yes"\nmsgstr "Sí"\n\n'
            '# a note\nmsgid "Shared with: "\nmsgstr ""\n\n'
            '#, fuzzy\n#~ msgid "Shared with:"\n#~ msgstr "Compartido con:"\n\n'
            'msgid "No"\nmsgstr "No"\n',
        )

        self.assertIn(
            '# a note\n#, fuzzy\nmsgid "Shared with: "\nmsgstr "Compartido con: "\n',
            output,
        )
        self.assertIn('\n\nmsgid "No"\nmsgstr "No"\n', output)
        self.assertIn('#, fuzzy\n#~ msgid "Shared with:"\n', output)

    def test_a_blank_translation_is_not_reused(self):
        output = self.refresh(
            'msgid "Note: "\nmsgstr ""\n',
            'msgid "Note:"\nmsgstr " "\n',
        )

        self.assertIn('msgid "Note: "\nmsgstr ""\n', output)

    def test_a_different_message_stays_untranslated(self):
        output = self.refresh(
            'msgid "Shared  with"\nmsgstr ""\n',
            'msgid "Shared with"\nmsgstr "Compartido con"\n',
        )

        self.assertIn('msgid "Shared  with"\nmsgstr ""\n', output)


class PluralEntryTests(unittest.TestCase):
    """Plural entries (msgid_plural / msgstr[N]) are preserved without corruption."""

    def write_catalogs(self, pot_text, po_text):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        pot = os.path.join(folder, "messages.pot")
        po = os.path.join(folder, "es.po")
        with open(pot, "w", encoding="utf-8") as pot_fd:
            pot_fd.write(pot_text)
        with open(po, "w", encoding="utf-8") as po_fd:
            po_fd.write(po_text)
        return pot, po

    def test_a_plural_in_the_pot_file_is_written_cleanly(self):
        pot, po = self.write_catalogs(
            POT_HEADER
            + '#: js/a.js:1\nmsgid "Save"\nmsgstr ""\n'
            + '#: js/a.js:2\nmsgid "%d file"\nmsgid_plural "%d files"\n'
            'msgstr[0] ""\nmsgstr[1] ""\n',
            PO_HEADER,
        )

        pot2po.convert_pot_to_po(pot, po, "")

        with open(po + "_", "r", encoding="utf-8") as fd:
            output = fd.read()
        self.assertIn(
            'msgid "%d file"\nmsgid_plural "%d files"\nmsgstr[0] ""\nmsgstr[1] ""\n',
            output,
        )
        self.assertNotIn('msgid "lural', output)

    def test_a_plural_in_the_po_file_preserves_translations_and_flags(self):
        pot, po = self.write_catalogs(
            POT_HEADER
            + '#: js/a.js:2\nmsgid "%d file"\nmsgid_plural "%d files"\n'
            'msgstr[0] ""\nmsgstr[1] ""\n',
            PO_HEADER
            + '#: js/a.js:2\n#, fuzzy\nmsgid "%d file"\nmsgid_plural "%d files"\n'
            'msgstr[0] "%d archivo"\nmsgstr[1] "%d archivos"\n',
        )

        pot2po.convert_pot_to_po(pot, po, "")

        with open(po + "_", "r", encoding="utf-8") as fd:
            output = fd.read()
        self.assertIn(
            '#, fuzzy\nmsgid "%d file"\nmsgid_plural "%d files"\n'
            'msgstr[0] "%d archivo"\nmsgstr[1] "%d archivos"\n',
            output,
        )

    def test_an_obsolete_plural_in_the_po_file_stays_obsolete(self):
        pot, po = self.write_catalogs(
            POT_HEADER + '#: js/a.js:1\nmsgid "Save"\nmsgstr ""\n',
            PO_HEADER
            + '#: js/a.js:2\nmsgid "%d file"\nmsgid_plural "%d files"\n'
            'msgstr[0] "%d archivo"\nmsgstr[1] "%d archivos"\n',
        )

        pot2po.convert_pot_to_po(pot, po, "")

        with open(po + "_", "r", encoding="utf-8") as fd:
            output = fd.read()
        self.assertIn(
            '#~ msgid "%d file"\n#~ msgid_plural "%d files"\n'
            '#~ msgstr[0] "%d archivo"\n#~ msgstr[1] "%d archivos"\n',
            output,
        )

    def test_a_wrapped_entry_is_still_carried_over(self):
        pot, po = self.write_catalogs(
            POT_HEADER
            + '#: js/a.js:1\nmsgid "Save"\nmsgstr ""\n'
            + '#: js/a.js:2\nmsgid ""\n"A message the extraction tool wrapped "\n'
            '"over two lines"\nmsgstr ""\n',
            PO_HEADER,
        )

        pot2po.convert_pot_to_po(pot, po, "")

        with open(po + "_", "r", encoding="utf-8") as fd:
            output = fd.read()
        self.assertIn('msgid "A message the extraction tool wrapped over two lines"', output)


if __name__ == "__main__":
    unittest.main()
