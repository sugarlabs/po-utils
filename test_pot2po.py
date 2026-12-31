# Copyright (C) 2026 Sugar Labs
#
# SPDX-License-Identifier: GPL-3.0-or-later

import os
import shutil
import tempfile
import unittest
from pathlib import Path

import pot2po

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
    """Refreshing a catalogue must not lose what the translators wrote."""

    def convert(self, pot_text, po_text):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        pot = os.path.join(folder, "messages.pot")
        po = os.path.join(folder, "es.po")
        with open(pot, "w", encoding="utf-8") as pot_fd:
            pot_fd.write(pot_text)
        with open(po, "w", encoding="utf-8") as po_fd:
            po_fd.write(po_text)
        pot2po.convert_pot_to_po(pot, po, "")
        return Path(po + "_").read_text(encoding="utf-8")

    def test_keeps_a_translation_split_over_several_lines(self):
        pot = POT_HEADER + '#: js/a.js:1\nmsgid "Hello there"\nmsgstr ""\n'
        po = (
            PO_HEADER
            + '#: js/a.js:1\nmsgid "Hello there"\nmsgstr ""\n'
            '"Este es un texto largo que el traductor dividio "\n'
            '"en varias lineas."\n'
        )

        output = self.convert(pot, po)

        self.assertIn(
            'msgstr "Este es un texto largo que el traductor dividio en varias lineas."',
            output,
        )

    def test_keeps_the_header(self):
        pot = POT_HEADER + '#: js/a.js:1\nmsgid "Hello there"\nmsgstr ""\n'
        po = PO_HEADER + '#: js/a.js:1\nmsgid "Hello there"\nmsgstr "Hola"\n'

        output = self.convert(pot, po)

        self.assertIn('"Language: es\\n"', output)

    def test_matches_a_msgid_split_over_several_lines(self):
        pot = (
            POT_HEADER
            + '#: js/a.js:1\nmsgid ""\n"A long message that the pot file "\n'
            '"splits over two lines"\nmsgstr ""\n'
        )
        po = (
            PO_HEADER
            + '#: js/a.js:1\nmsgid "A long message that the pot file splits over two lines"\n'
            'msgstr "Un mensaje largo"\n'
        )

        output = self.convert(pot, po)

        self.assertIn('msgstr "Un mensaje largo"', output)

    def test_keeps_a_plain_translation(self):
        pot = POT_HEADER + '#: js/a.js:1\nmsgid "Goodbye"\nmsgstr ""\n'
        po = PO_HEADER + '#: js/a.js:1\nmsgid "Goodbye"\nmsgstr "Adios"\n'

        output = self.convert(pot, po)

        self.assertIn('msgid "Goodbye"\nmsgstr "Adios"', output)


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
