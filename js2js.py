#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>

# Convert _('') strings in JS and JSON files using a PO file.
# How to use: js2js.py js-path po-file

import glob
import os
import re
import sys

from po_strings import JS_FOLDERS, unescape

# A JS string can hold backslash escapes, e.g. _('it\'s fine').
# The string can be on the line after _(, and be followed by a trailing comma.
STRING_RE = re.compile(
    r"""(?P<start>_\(\s*)(?P<quote>['"])(?P<text>(?:\\.|(?!(?P=quote))[^\\\n])*?)"""
    r"""(?P=quote)(?P<end>\s*,?\s*\))"""
)


def po_key(text):
    """Return the msgid a PO file uses for this JS string.

    PO only escapes double quotes, so an escaped apostrophe in a
    single-quoted JS string appears unescaped in the catalog.
    """
    return text.replace("\\'", "'")


def js_text(text, quote):
    """Return text that can be placed inside a JS string using quote.

    Escapes that are already present are left alone; any bare quote that
    would end the literal early is escaped.
    """
    escaped = []
    index = 0
    while index < len(text):
        character = text[index]
        if character == '\\' and index + 1 < len(text):
            escaped.append(text[index:index + 2])
            index += 2
            continue
        if character == quote:
            escaped.append('\\' + character)
        else:
            escaped.append(character)
        index += 1
    return ''.join(escaped)


def translate(source, translations):
    """Translate both quote styles without discarding earlier replacements."""
    def replace(match):
        quote = match['quote']
        text = match['text']
        phrase = translations.get(po_key(text))
        if phrase is None:
            phrase = translations.get(text, text)
        return match['start'] + quote + js_text(phrase, quote) + quote + match['end']

    return STRING_RE.sub(replace, source)


def mine_js_file(js_pathname, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            if line.startswith('msgid '):
                key = unescape(line[7:-2])
            elif line.startswith('msgstr ') and line[8:-2]:
                po_dict[key] = unescape(line[8:-2])

    sources = [(folder, '.js') for folder in JS_FOLDERS]
    sources.append(('plugins', '.json'))
    for folder, extension in sources:
        paths = glob.glob(os.path.join(js_pathname, folder, '*' + extension))
        print(paths)
        for path in paths:
            output_path = path[:-len(extension)] + '_' + extension
            with open(path, encoding='utf-8') as source:
                with open(output_path, 'w', encoding='utf-8') as output:
                    output.write(translate(source.read(), po_dict))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        print('js2js.py js-path po-file')
    else:
        mine_js_file(sys.argv[1], sys.argv[2])
