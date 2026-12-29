#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>

# Convert _('') strings in JS and JSON files using a PO file.
# How to use: js2js.py js-path po-file

import glob
import os
import re
import sys

from po_strings import escape, unescape


def translate_line(line, translations):
    """Translate both quote styles without discarding earlier replacements.

    The text between the quotes is JS source and the keys come from a PO
    file, so both are unescaped before they are compared.  The translation
    is escaped for the quote style it goes into, so a translation holding
    that quote does not break the file.
    """
    def replace(match):
        quote = match[1]
        message = unescape(match[2])
        translated = translations.get(message, message)
        return '_(' + quote + escape(translated, quote) + quote + ')'

    return re.sub(r'''_\((['"])(.*?)\1\)''', replace, line)


def mine_js_file(js_pathname, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            if line.startswith('msgid '):
                key = unescape(line[7:-2])
            elif line.startswith('msgstr ') and line[8:-2]:
                po_dict[key] = unescape(line[8:-2])

    for folder, extension in (('js', '.js'), ('plugins', '.json')):
        paths = glob.glob(os.path.join(js_pathname, folder, '*' + extension))
        print(paths)
        for path in paths:
            output_path = path[:-len(extension)] + '_' + extension
            with open(path, encoding='utf-8') as source:
                with open(output_path, 'w', encoding='utf-8') as output:
                    for line in source:
                        output.write(translate_line(line, po_dict))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('js2js.py js-path po-file')
    else:
        mine_js_file(sys.argv[1], sys.argv[2])
