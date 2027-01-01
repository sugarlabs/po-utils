import os
import tempfile
import unittest

from ConvertPOtoINI import convert_po_to_ini


class TestConvertPoToIni(unittest.TestCase):
    def test_wrapped_entry_is_kept(self):
        po = ('msgid ""\n"Line one "\n"line two"\nmsgstr "Wrapped"\n\n'
              'msgid "Control"\nmsgstr "Works"\n')
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "es.po")
            with open(path, "w", encoding="utf-8") as f:
                f.write(po)
            text, lang = convert_po_to_ini(path)
        self.assertEqual(lang, "es")
        self.assertEqual(
            text, "[es]\nLine-one-line-two = Wrapped\nControl = Works\n")


if __name__ == "__main__":
    unittest.main()
