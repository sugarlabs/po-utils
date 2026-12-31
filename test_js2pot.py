import os
import shutil
import subprocess
import sys
import tempfile
import unittest

import js2pot


class MinePathTest(unittest.TestCase):
    def test_finds_strings_on_the_line_after_the_call(self):
        source = """
//.TRANS: a note
_("same line");
_(
    "next line"
);
_('single "quoted"');
_("escaped \\"quote\\"");
"""
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.js")
            with open(path, "w", encoding="utf-8") as js_fd:
                js_fd.write(source)
            js2pot.mine_path([path], "js")

        self.assertEqual(
            js2pot.js_list,
            ["same line", "next line", 'single "quoted"', 'escaped \\"quote\\"'],
        )
        self.assertEqual(js2pot.js_line_numbers_dict["next line"], ["js/a.js:4"])
        self.assertEqual(js2pot.js_trans_dict, {"same line": [" a note\n"]})


HEADER = (
    'msgid ""\n'
    'msgstr ""\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    "\n"
)


class PotOutputTest(unittest.TestCase):
    """The POT js2pot writes has to stay valid for the translation tools."""

    def setUp(self):
        js2pot.js_list = []
        js2pot.js_trans_dict = {}
        js2pot.js_line_numbers_dict = {}

    def mine(self, source, pot_text):
        folder = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, folder, True)
        project = os.path.join(folder, "project")
        os.makedirs(os.path.join(project, "js"))
        with open(os.path.join(project, "js", "a.js"), "w", encoding="utf-8") as js_fd:
            js_fd.write(source)
        pot = os.path.join(folder, "messages.pot")
        with open(pot, "w", encoding="utf-8") as pot_fd:
            pot_fd.write(pot_text)
        js2pot.mine_js_files(project, pot)
        with open(pot + "_", "r", encoding="utf-8") as out_fd:
            return out_fd.read()

    def test_escaped_apostrophe_becomes_a_plain_apostrophe(self):
        output = self.mine("_('it\\'s fine');\n", HEADER)
        self.assertIn('msgid "it\'s fine"\n', output)
        self.assertNotIn("\\'", output)

    def test_message_with_a_quote_is_not_also_written_as_obsolete(self):
        pot = HEADER + '#: js/a.js:1\nmsgid "Say \\"hi\\""\nmsgstr ""\n\n'
        output = self.mine("_('Say \"hi\"');\n", pot)
        self.assertEqual(output.count('msgid "Say \\"hi\\""\n'), 1)
        self.assertNotIn("#~ msgid", output)

    def test_a_double_quoted_message_is_written_with_one_escape(self):
        output = self.mine('_("Say \\"hi\\"");\n', HEADER)
        self.assertIn('msgid "Say \\"hi\\""\n', output)
        self.assertNotIn('\\\\"', output)
        self.assertNotIn("#~ msgid", output)

    def test_header_is_not_written_as_an_obsolete_message(self):
        output = self.mine('_("plain message");\n', HEADER)
        self.assertIn('msgid "plain message"', output)
        self.assertNotIn('#~ msgid ""', output)


if __name__ == "__main__":
    unittest.main()


class TemplateLiteralTest(unittest.TestCase):
    """A _() call written with a template literal is skipped, so it is reported."""

    def setUp(self):
        js2pot.js_list = []
        js2pot.js_trans_dict = {}
        js2pot.js_line_numbers_dict = {}
        js2pot.js_template_warnings = []

    def write_project(self, folder, source):
        js_folder = os.path.join(folder, "js")
        os.makedirs(js_folder)
        with open(os.path.join(js_folder, "a.js"), "w", encoding="utf-8") as js_fd:
            js_fd.write(source)
        pot_path = os.path.join(folder, "in.pot")
        with open(pot_path, "w", encoding="utf-8") as pot_fd:
            pot_fd.write(HEADER)
        return pot_path

    def test_a_template_literal_call_is_reported_with_its_line(self):
        source = 'this.textMsg(_("plain"), 1);\nthis.textMsg(_(`Hi ${name}`), 1);\n'
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.js")
            with open(path, "w", encoding="utf-8") as js_fd:
                js_fd.write(source)
            js2pot.mine_path([path], "js")

        # The plain string is still mined; the template call is reported.
        self.assertEqual(js2pot.js_list, ["plain"])
        self.assertEqual(js2pot.js_template_warnings, ["js/a.js:2"])

    def test_a_plain_string_is_not_reported(self):
        source = 'this.textMsg(_("plain"), 1);\n'
        with tempfile.TemporaryDirectory() as folder:
            path = os.path.join(folder, "a.js")
            with open(path, "w", encoding="utf-8") as js_fd:
                js_fd.write(source)
            js2pot.mine_path([path], "js")

        self.assertEqual(js2pot.js_template_warnings, [])

    def test_strict_mode_exits_non_zero_when_a_call_is_skipped(self):
        source = "this.textMsg(_(`Hi ${name}`), 1);\n"
        with tempfile.TemporaryDirectory() as folder:
            pot_path = self.write_project(folder, source)
            strict = subprocess.run(
                [sys.executable, "js2pot.py", "--strict", folder, pot_path],
                capture_output=True,
                text=True,
            )
            lenient = subprocess.run(
                [sys.executable, "js2pot.py", folder, pot_path],
                capture_output=True,
                text=True,
            )

        self.assertEqual(strict.returncode, 1)
        self.assertIn("js/a.js:1", strict.stderr)
        self.assertIn("template literal", strict.stderr)
        self.assertEqual(lenient.returncode, 0)
        self.assertIn("js/a.js:1", lenient.stderr)
