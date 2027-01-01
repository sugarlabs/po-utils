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

    def run_po2po(self, new_text, ignore_case, old_text=OLD):
        for name, text in (("old.po", old_text), ("new.po", new_text)):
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

    def check(self, old, new, expected):
        for ignore_case in (False, True):
            with self.subTest(ignore_case=ignore_case):
                self.assertEqual(
                    self.run_po2po(new, ignore_case, old), expected)

    def test_wrapped_msgid_does_not_match_other_entry(self):
        old = 'msgid ""\n"Delete the file"\nmsgstr "Borrar el archivo"\n'
        new = 'msgid ""\n"Save the file"\nmsgstr ""\n'
        self.check(old, new, new)

    def test_wrapped_old_translation_is_carried_over(self):
        old = 'msgid "hello"\nmsgstr ""\n"nama"\n"ste"\n'
        new = 'msgid "hello"\nmsgstr ""\n'
        self.check(old, new, OLD)

    def test_header_is_unchanged(self):
        old = 'msgid ""\nmsgstr ""\n"Language: es\\n"\n'
        new = 'msgid ""\nmsgstr ""\n"Language: fr\\n"\n'
        self.check(old, new, new)


if __name__ == "__main__":
    unittest.main()
