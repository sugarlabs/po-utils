#!/usr/bin/env python
# -*- coding: utf-8 -*-
# Copyright (C) 2026 Sugar Labs
#
# SPDX-License-Identifier: GPL-3.0-or-later

# Read the strings of a PO file the way the translation tools do.

import os

# Folders that hold other people's code: libraries and installed packages.
SKIP_FOLDERS = ('lib', 'node_modules')

# A PO string is written with escapes: a quote is stored as \" and a newline
# as \n.  The text these scripts look up comes from the JS or SVG source, so
# the two have to be compared as the message they stand for, not as the bytes
# in the file.

_ESCAPES = {
    'n': '\n',
    't': '\t',
    'r': '\r',
    '"': '"',
    '\\': '\\',
    "'": "'",
}


def find_files(root, extension):
    """Return every file under root with this extension, sorted.

    Hidden folders and the ones in SKIP_FOLDERS are not searched.
    """
    found = []
    for folder, subfolders, names in os.walk(root):
        subfolders[:] = [name for name in subfolders
                         if name not in SKIP_FOLDERS and not name.startswith('.')]
        found.extend(os.path.join(folder, name) for name in names
                     if name.endswith(extension))
    return sorted(found)


def unescape(text):
    """Return the message a PO string body stands for."""
    out = []
    index = 0
    while index < len(text):
        character = text[index]
        if character == '\\' and index + 1 < len(text):
            following = text[index + 1]
            out.append(_ESCAPES.get(following, following))
            index += 2
            continue
        out.append(character)
        index += 1
    return ''.join(out)


def read_po(path):
    """Return the translated entries of a PO file as a {msgid: msgstr} dict.

    A long message is written over several lines, so the pieces are put back
    together here; the readers in this directory used to look at one line at a
    time and drop any entry the PO tools had wrapped.  Both sides come back as
    the text they stand for, with the PO escapes resolved, so they can be
    compared with the strings of a JS or SVG file.  The file header, entries
    with no translation yet and plural forms are left out.
    """
    entries = {}
    msgid = None
    msgstr = None
    header = False
    field = None
    first = True

    def keep():
        if msgid and not header and msgstr:
            entries[msgid] = msgstr

    with open(path, encoding='utf-8') as po_fd:
        for line in po_fd:
            text = line.rstrip('\r\n')
            if text.startswith('msgid '):
                keep()
                msgid = unescape(text[7:-1])
                msgstr = None
                # Only the first entry can be the file header; every other
                # empty msgid is a long message the PO tools wrapped.
                header = msgid == '' and first
                first = False
                field = 'msgid'
            elif text.startswith('msgstr '):
                msgstr = unescape(text[8:-1])
                field = 'msgstr'
            elif text.startswith('"'):
                if field == 'msgid':
                    msgid = (msgid or '') + unescape(text[1:-1])
                elif field == 'msgstr':
                    msgstr = (msgstr or '') + unescape(text[1:-1])
            else:
                field = None
        keep()

    return entries


def escape(text, quote):
    """Escape a message so it can be written inside a JS or JSON string.

    ``quote`` is the quote character of the string being replaced: the
    translation is inserted into the same quote style as the original, so it
    needs that quote escaped and the other one left alone.
    """
    escaped = text.replace('\\', '\\\\')
    escaped = escaped.replace('\n', '\\n').replace('\t', '\\t')
    escaped = escaped.replace('\r', '\\r')
    return escaped.replace(quote, '\\' + quote)
