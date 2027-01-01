# Copyright (C) 2026 Sugar Labs
#
# SPDX-License-Identifier: GPL-3.0-or-later

import tempfile
import unittest
from pathlib import Path

from po_strings import read_po


class ReadPoTests(unittest.TestCase):
    def read(self, text):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'es.po'
            path.write_text(text, encoding='utf-8')
            return read_po(str(path))

    def test_joins_a_wrapped_entry(self):
        entries = self.read(
            'msgid ""\n'
            '"Project-Id-Version: sample\\n"\n'
            'msgstr ""\n'
            '"Content-Type: text/plain; charset=UTF-8\\n"\n'
            '\n'
            'msgid ""\n'
            '"This is a long message that the tools wrap onto "\n'
            '"a second line"\n'
            'msgstr ""\n'
            '"Este es un mensaje largo que las herramientas "\n'
            '"dividen en dos lineas"\n'
        )
        self.assertEqual(entries, {
            'This is a long message that the tools wrap onto a second line':
            'Este es un mensaje largo que las herramientas dividen en dos '
            'lineas',
        })

    def test_skips_the_header_and_untranslated_entries(self):
        entries = self.read(
            'msgid ""\n'
            '"Project-Id-Version: sugar\\n"\n'
            'msgstr ""\n'
            '"Content-Type: text/plain; charset=UTF-8\\n"\n'
            '\n'
            'msgid "Hi"\n'
            'msgstr ""\n'
        )
        self.assertEqual(entries, {})

    def test_reads_escaped_strings(self):
        entries = self.read('msgid "Say \\"hi\\""\nmsgstr "Di \\"hola\\""\n')
        self.assertEqual(entries, {'Say "hi"': 'Di "hola"'})

    def test_reads_a_file_with_crlf_line_endings(self):
        entries = self.read('msgid "Hi"\r\nmsgstr "Hola"\r\n')
        self.assertEqual(entries, {'Hi': 'Hola'})

    def test_leaves_out_plural_forms(self):
        entries = self.read(
            'msgid "one file"\n'
            'msgid_plural "many files"\n'
            'msgstr[0] "un archivo"\n'
            'msgstr[1] "muchos archivos"\n'
        )
        self.assertEqual(entries, {})


if __name__ == '__main__':
    unittest.main()
