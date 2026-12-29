import tempfile
import unittest
from pathlib import Path

from svg2svg import mine_svg_file


class SvgTranslationTests(unittest.TestCase):
    def test_translates_every_tspan_and_preserves_other_content(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'picture.v1.svg'
            catalog = Path(directory) / 'es.po'
            source.write_text('<svg><tspan>One</tspan><path/><tspan class="x">Two</tspan><tspan>Keep</tspan></svg>\n', encoding='utf-8')
            catalog.write_text('msgid "One"\nmsgstr "Uno"\nmsgid "Two"\nmsgstr "Dos"\n', encoding='utf-8')

            mine_svg_file(str(source), str(catalog))

            output = Path(directory) / 'picture.v1_.svg'
            self.assertEqual(
                output.read_text(encoding='utf-8'),
                '<svg><tspan>Uno</tspan><path/><tspan class="x">Dos</tspan><tspan>Keep</tspan></svg>\n',
            )

    def test_reads_escaped_po_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'picture.svg'
            catalog = Path(directory) / 'es.po'
            source.write_text('<svg><tspan>Say "hi"</tspan></svg>\n', encoding='utf-8')
            catalog.write_text('msgid "Say \\"hi\\""\nmsgstr "Decir \\"hola\\""\n', encoding='utf-8')

            mine_svg_file(str(source), str(catalog))

            self.assertEqual(
                (Path(directory) / 'picture_.svg').read_text(encoding='utf-8'),
                '<svg><tspan>Decir "hola"</tspan></svg>\n',
            )


if __name__ == '__main__':
    unittest.main()
