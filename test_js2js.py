import tempfile
import unittest
from pathlib import Path

from js2js import mine_js_file, translate_line


class JsTranslationTests(unittest.TestCase):
    def test_mixed_quotes_on_one_line(self):
        line = "const x = _('Hi') + _(\"Bye\");\n"
        self.assertEqual(
            translate_line(line, {'Hi': 'Hola', 'Bye': 'Adios'}),
            "const x = _('Hola') + _(\"Adios\");\n",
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



    def test_translates_a_message_whose_po_entry_is_escaped(self):
        self.assertEqual(
            translate_line("const x = _('It\\'s');\n", {"It's": 'Es'}),
            "const x = _('Es');\n",
        )

    def test_escapes_a_translation_that_holds_the_quote_style(self):
        self.assertEqual(
            translate_line("_('a');\n", {'a': "it's"}),
            "_('it\\'s');\n",
        )
        self.assertEqual(
            translate_line('_("a");\n', {'a': 'say "hi"'}),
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


if __name__ == '__main__':
    unittest.main()
