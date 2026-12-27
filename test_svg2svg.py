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

    def test_xml_entities_in_source_and_translation(self):
        import xml.etree.ElementTree as ET

        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'labels.svg'
            catalog = Path(directory) / 'es.po'
            source.write_text(
                '<svg><tspan>A &amp; B</tspan><tspan>Keep &amp; this</tspan></svg>',
                encoding='utf-8',
            )
            catalog.write_text('msgid "A & B"\nmsgstr "Uno & dos < tres"\n', encoding='utf-8')
            mine_svg_file(str(source), str(catalog))
            result = source.with_name('labels_.svg').read_text(encoding='utf-8')
            self.assertEqual(ET.fromstring(result)[0].text, 'Uno & dos < tres')
            self.assertIn('<tspan>Keep &amp; this</tspan>', result)


if __name__ == '__main__':
    unittest.main()
