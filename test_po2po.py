import os
import tempfile
import unittest

from po2po import mine_from_po_to_po

OLD = 'msgid "hello"\nmsgstr "namaste"\n'


class TestPo2Po(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)  # po2po writes tmp.po in the current folder

    def run_po2po(self, new_text, ignore_case, old=OLD):
        for name, text in (("old.po", old), ("new.po", new_text)):
            with open(name, "w", encoding="utf-8") as f:
                f.write(text)
        mine_from_po_to_po("old.po", "new.po", ignore_case)
        with open("tmp.po", encoding="utf-8") as f:
            return f.read()

    def test_multiline_translation_is_kept(self):
        new = 'msgid "hello"\nmsgstr ""\n"bonjour"\n'
        for ignore_case in (False, True):
            with self.subTest(ignore_case=ignore_case):
                self.assertEqual(self.run_po2po(new, ignore_case), new)

    def test_empty_translation_is_filled(self):
        new = 'msgid "hello"\nmsgstr ""\n'
        for ignore_case in (False, True):
            with self.subTest(ignore_case=ignore_case):
                self.assertEqual(self.run_po2po(new, ignore_case), OLD)

    def test_fills_a_wrapped_entry(self):
        old = ('msgid ""\n'
               '"Project-Id-Version: sample\\n"\n'
               'msgstr ""\n'
               '"Content-Type: text/plain; charset=UTF-8\\n"\n'
               '\n'
               'msgid ""\n'
               '"A long message that the PO tools wrap over two lines"\n'
               'msgstr ""\n'
               '"Un mensaje largo"\n')
        new = ('msgid ""\n'
               '"A long message that the PO tools wrap over two lines"\n'
               'msgstr ""\n')
        expected = ('msgid ""\n'
                    '"A long message that the PO tools wrap over two lines"\n'
                    'msgstr "Un mensaje largo"\n')
        for ignore_case in (False, True):
            with self.subTest(ignore_case=ignore_case):
                self.assertEqual(self.run_po2po(new, ignore_case, old=old),
                                 expected)

    def test_escapes_a_translation_that_holds_a_quote(self):
        old = 'msgid "hello"\nmsgstr "na\\"maste"\n'
        new = 'msgid "hello"\nmsgstr ""\n'
        self.assertEqual(self.run_po2po(new, False, old=old),
                         'msgid "hello"\nmsgstr "na\\"maste"\n')


if __name__ == "__main__":
    unittest.main()
