import tempfile
import unittest
from pathlib import Path

from js2js import mine_js_file, translate


class JsTranslationTests(unittest.TestCase):
    def test_mixed_quotes_on_one_line(self):
        line = "const x = _('Hi') + _(\"Bye\");\n"
        self.assertEqual(
            translate(line, {'Hi': 'Hola', 'Bye': 'Adios'}),
            "const x = _('Hola') + _(\"Adios\");\n",
        )

    def test_apostrophe_in_translation_is_escaped(self):
        self.assertEqual(
            translate("_('Open file');", {'Open file': "Apri l'file"}),
            "_('Apri l\\'file');",
        )

    def test_escaped_apostrophe_matches_po_msgid(self):
        self.assertEqual(
            translate("_('it\\'s fine');", {"it's fine": 'Va bene'}),
            "_('Va bene');",
        )

    def test_quote_in_translation_is_escaped(self):
        self.assertEqual(
            translate('_("Say \\"hi\\"");', {'Say \\"hi\\"': 'Di "ciao"'}),
            '_("Di \\"ciao\\"");',
        )

    def test_js_and_json_output(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'js').mkdir()
            (root / 'plugins').mkdir()
            source = "_('Hi') + _(\"Bye\")\n"
            (root / 'js' / 'app.js').write_text(source, encoding='utf-8')
            (root / 'plugins' / 'plugin.json').write_text(source, encoding='utf-8')
            catalog = root / 'es.po'
            catalog.write_text('msgid "Hi"\nmsgstr "Hola"\nmsgid "Bye"\nmsgstr "Adios"\n', encoding='utf-8')

            mine_js_file(str(root), str(catalog))

            expected = "_('Hola') + _(\"Adios\")\n"
            self.assertEqual((root / 'js' / 'app_.js').read_text(encoding='utf-8'), expected)
            self.assertEqual((root / 'plugins' / 'plugin_.json').read_text(encoding='utf-8'), expected)

    def test_po_file_with_apostrophe_stays_valid_js(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'js').mkdir()
            (root / 'plugins').mkdir()
            (root / 'js' / 'app.js').write_text("_('Open file')\n", encoding='utf-8')
            catalog = root / 'it.po'
            catalog.write_text('msgid "Open file"\nmsgstr "Apri l\'file"\n', encoding='utf-8')

            mine_js_file(str(root), str(catalog))

            self.assertEqual(
                (root / 'js' / 'app_.js').read_text(encoding='utf-8'),
                "_('Apri l\\'file')\n",
            )



    def test_translates_a_message_whose_po_entry_is_escaped(self):
        self.assertEqual(
            translate("const x = _('It\\'s');\n", {"It's": 'Es'}),
            "const x = _('Es');\n",
        )

    def test_escapes_a_translation_that_holds_the_quote_style(self):
        self.assertEqual(
            translate("_('a');\n", {'a': "it's"}),
            "_('it\\'s');\n",
        )
        self.assertEqual(
            translate('_("a");\n', {'a': 'say "hi"'}),
            '_("say \\"hi\\"");\n',
        )

    def test_reads_escaped_po_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'js').mkdir()
            (root / 'js' / 'app.js').write_text('x = _(' + "'" + 'Say "hi"' + "'" + ');\n', encoding='utf-8')
            catalog = root / 'es.po'
            catalog.write_text('msgid "Say \\"hi\\""\nmsgstr "Decir \\"hola\\""\n', encoding='utf-8')

            mine_js_file(str(root), str(catalog))

            self.assertEqual(
                (root / 'js' / 'app_.js').read_text(encoding='utf-8'),
                'x = _(' + "'" + 'Decir "hola"' + "'" + ');\n',
            )

    def test_translates_a_message_the_po_file_wraps(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / 'js').mkdir()
            (root / 'plugins').mkdir()
            (root / 'js' / 'app.js').write_text(
                "_('This is a very long message that the translation tools "
                "wrap onto a second line')\n", encoding='utf-8')
            catalog = root / 'es.po'
            catalog.write_text(
                'msgid ""\n'
                '"Project-Id-Version: sample\\n"\n'
                'msgstr ""\n'
                '"Content-Type: text/plain; charset=UTF-8\\n"\n'
                '\n'
                'msgid ""\n'
                '"This is a very long message that the translation tools "\n'
                '"wrap onto a second line"\n'
                'msgstr ""\n'
                '"Este es un mensaje muy largo que las herramientas de "\n'
                '"traduccion dividen en una segunda linea"\n', encoding='utf-8')

            mine_js_file(str(root), str(catalog))

            self.assertEqual(
                (root / 'js' / 'app_.js').read_text(encoding='utf-8'),
                "_('Este es un mensaje muy largo que las herramientas de "
                "traduccion dividen en una segunda linea')\n")

    def test_translates_a_call_split_over_lines(self):
        self.assertEqual(
            translate("x = _(\n    'Hi',\n);\n", {'Hi': 'Hola'}),
            "x = _(\n    'Hola',\n);\n",
        )

    def test_translates_every_folder_except_libraries(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            searched = ['.', 'js', 'js/blocks', 'planet/js', 'new/deeper/folder']
            skipped = ['lib', 'planet/lib', 'node_modules/pkg', '.git']
            for folder in searched + skipped:
                (root / folder).mkdir(parents=True, exist_ok=True)
                (root / folder / 'app.js').write_text("_('Hi')\n", encoding='utf-8')
            catalog = root / 'es.po'
            catalog.write_text('msgid "Hi"\nmsgstr "Hola"\n', encoding='utf-8')

            mine_js_file(str(root), str(catalog))

            for folder in searched:
                output = root / folder / 'app_.js'
                self.assertEqual(output.read_text(encoding='utf-8'), "_('Hola')\n", folder)
            for folder in skipped:
                self.assertFalse((root / folder / 'app_.js').exists(), folder)


if __name__ == '__main__':
    unittest.main()
