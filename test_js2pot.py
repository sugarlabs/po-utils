import os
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


if __name__ == "__main__":
    unittest.main()
