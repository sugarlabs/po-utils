# Copyright (C) 2026 Sugar Labs
#
# SPDX-License-Identifier: GPL-3.0-or-later

import configparser
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

DRIVER = Path(__file__).with_name("ConvertPOstoINI.py")

HEADER = (
    'msgid ""\n'
    'msgstr ""\n'
    '"Content-Type: text/plain; charset=UTF-8\\n"\n'
    "\n"
)


class CombinedIniTests(unittest.TestCase):
    """The file the driver writes has to be readable as an INI file."""

    def run_driver(self, directory, catalogs):
        root = Path(directory)
        for language, translation in catalogs.items():
            (root / (language + ".po")).write_text(
                HEADER + 'msgid "Hello"\nmsgstr "%s"\n' % translation,
                encoding="utf-8",
            )
        subprocess.run(
            [sys.executable, str(DRIVER)],
            cwd=directory,
            check=True,
            capture_output=True,
        )
        ini = configparser.ConfigParser()
        ini.read(root / "myini.ini")
        return ini

    def test_english_entries_land_in_a_section(self):
        with tempfile.TemporaryDirectory() as directory:
            ini = self.run_driver(directory, {"en": "Hello", "fr": "Bonjour"})

        self.assertEqual(dict(ini["en"]), {"hello": "Hello"})
        self.assertEqual(dict(ini["fr"]), {"hello": "Bonjour"})

    def test_english_only_still_parses(self):
        with tempfile.TemporaryDirectory() as directory:
            ini = self.run_driver(directory, {"en": "Hello"})

        self.assertEqual(dict(ini["en"]), {"hello": "Hello"})


if __name__ == "__main__":
    unittest.main()
