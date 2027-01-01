import tempfile
import unittest
from xml.dom import minidom
from xml.parsers.expat import ExpatError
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
                minidom.parse(str(output)).documentElement.toxml(),
                '<svg><tspan>Uno</tspan><path/><tspan class="x">Dos</tspan><tspan>Keep</tspan></svg>',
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

    def test_translates_a_label_the_po_file_wraps(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'labels.svg'
            catalog = Path(directory) / 'es.po'
            source.write_text(
                '<svg><tspan>A label long enough that the po file wraps '
                'it over two lines</tspan></svg>', encoding='utf-8')
            catalog.write_text(
                'msgid ""\n'
                '"Project-Id-Version: sample\\n"\n'
                'msgstr ""\n'
                '"Content-Type: text/plain; charset=UTF-8\\n"\n'
                '\n'
                'msgid ""\n'
                '"A label long enough that the po file wraps it over two "\n'
                '"lines"\n'
                'msgstr ""\n'
                '"Una etiqueta lo bastante larga como para que el archivo "\n'
                '"po la divida en dos lineas"\n', encoding='utf-8')

            mine_svg_file(str(source), str(catalog))

            output = Path(directory) / 'labels_.svg'
            self.assertIn(
                'Una etiqueta lo bastante larga como para que el archivo po '
                'la divida en dos lineas',
                output.read_text(encoding='utf-8'))


class SvgXmlEdgeCases(unittest.TestCase):
    def translate(self, svg, catalog='msgid "Hello"\nmsgstr "Bonjour"\n'):
        with tempfile.TemporaryDirectory(suffix='.assets') as directory:
            source = Path(directory) / 'drawing.v2.svg'
            source.write_text(svg, encoding='utf-8')
            po = Path(directory) / 'fr.po'
            po.write_text(catalog, encoding='utf-8')
            mine_svg_file(str(source), str(po))
            self.assertEqual(source.read_text(encoding='utf-8'), svg)
            return (Path(directory) / 'drawing.v2_.svg').read_text(encoding='utf-8')

    def test_numeric_and_named_entities(self):
        for text in ('Hello', '&#72;ello', '&#x48;ello'):
            with self.subTest(text=text):
                result = self.translate('<svg><tspan>' + text + '</tspan></svg>')
                self.assertIn('<tspan>Bonjour</tspan>', result)
        result = self.translate(
            '<svg><tspan>&quot;A&quot; &amp; &apos;B&apos;</tspan></svg>',
            'msgid "Unmatched"\nmsgstr "Other"\n',
        )
        self.assertEqual(minidom.parseString(result).getElementsByTagName('tspan')[0].firstChild.data, '"A" & \'B\'')

    def test_namespace_and_quoted_attribute(self):
        result = self.translate('<svg:svg xmlns:svg="http://www.w3.org/2000/svg"><svg:tspan data-label="a > b">Hello</svg:tspan></svg:svg>')
        span = minidom.parseString(result).getElementsByTagName('svg:tspan')[0]
        self.assertEqual(span.firstChild.data, 'Bonjour')
        self.assertEqual(span.getAttribute('data-label'), 'a > b')

    def test_nested_spans_and_foreign_namespace(self):
        result = self.translate('<svg xmlns="http://www.w3.org/2000/svg" xmlns:x="urn:other"><tspan>prefix <tspan font-weight="bold">Hello</tspan> suffix</tspan><x:tspan>Hello</x:tspan></svg>')
        doc = minidom.parseString(result)
        outer, inner = doc.getElementsByTagName('tspan')
        self.assertEqual(outer.firstChild.data, 'prefix ')
        self.assertEqual(outer.lastChild.data, ' suffix')
        self.assertEqual(inner.firstChild.data, 'Bonjour')
        self.assertEqual(inner.getAttribute('font-weight'), 'bold')
        self.assertEqual(doc.getElementsByTagName('x:tspan')[0].firstChild.data, 'Hello')

    def test_comments_processing_instructions_and_cdata(self):
        result = self.translate('<?xml version="1.0"?><?editor keep?><svg><!-- <tspan>Hello</tspan> --><tspan><![CDATA[Hello]]></tspan></svg>')
        self.assertIn('<?editor keep?>', result)
        self.assertIn('<!-- <tspan>Hello</tspan> -->', result)
        self.assertIn('<tspan>Bonjour</tspan>', result)

    def test_multiline_span_and_unicode_without_final_po_newline(self):
        result = self.translate('<svg><tspan\n x="1">Hello</tspan></svg>', 'msgid "Hello"\nmsgstr "こんにちは & <世界>"')
        span = minidom.parseString(result).getElementsByTagName('tspan')[0]
        self.assertEqual(span.firstChild.data, 'こんにちは & <世界>')

    def test_empty_and_untranslated_spans(self):
        result = self.translate('<svg><tspan/><tspan>Keep</tspan><tspan>Hello</tspan></svg>', 'msgid "Hello"\nmsgstr ""\n')
        spans = minidom.parseString(result).getElementsByTagName('tspan')
        self.assertFalse(spans[0].childNodes)
        self.assertEqual(spans[1].firstChild.data, 'Keep')
        self.assertEqual(spans[2].firstChild.data, 'Hello')

    def test_malformed_xml_preserves_existing_output(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'bad.svg'
            po = Path(directory) / 'fr.po'
            output = Path(directory) / 'bad_.svg'
            source.write_text('<svg><tspan>Hello</svg>', encoding='utf-8')
            po.write_text('msgid "Hello"\nmsgstr "Bonjour"\n', encoding='utf-8')
            output.write_text('existing output', encoding='utf-8')
            with self.assertRaises(ExpatError):
                mine_svg_file(str(source), str(po))
            self.assertEqual(output.read_text(encoding='utf-8'), 'existing output')


class SvgPoEscapes(unittest.TestCase):
    def test_reads_escaped_po_entries(self):
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / 'picture.svg'
            catalog = Path(directory) / 'es.po'
            source.write_text('<svg><tspan>Say "hi"</tspan></svg>\n', encoding='utf-8')
            catalog.write_text('msgid "Say \\"hi\\""\nmsgstr "Decir \\"hola\\""\n', encoding='utf-8')

            mine_svg_file(str(source), str(catalog))

            result = Path(directory) / 'picture_.svg'
            self.assertEqual(
                minidom.parseString(result.read_text(encoding='utf-8'))
                .getElementsByTagName('tspan')[0].firstChild.data,
                'Decir "hola"',
            )


if __name__ == '__main__':

    unittest.main()
