#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>

# Convert _('') strings in JS and JSON files using a PO file.
# How to use: js2js.py js-path po-file

import glob
import os
import re
import sys


def translate_line(line, translations):
    """Translate both quote styles without discarding earlier replacements."""
    return re.sub(
        r'''_\((['"])(.*?)\1\)''',
        lambda match: '_(' + match[1] + translations.get(match[2], match[2])
        + match[1] + ')',
        line,
    )


def mine_js_file(js_pathname, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            if line.startswith('msgid '):
                key = line[7:-2]
            elif line.startswith('msgstr ') and line[8:-2]:
                po_dict[key] = line[8:-2]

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
