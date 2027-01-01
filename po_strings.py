#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2026 - Sugar Labs

# Read the strings of a PO file the way the translation tools do.

# A PO string is written with escapes: a quote is stored as \" and a newline
# as \n.  The text these scripts look up comes from the JS or SVG source, so
# the two have to be compared as the message they stand for, not as the bytes
# in the file.

# The folders of a project that hold translatable JavaScript. js2pot reads
# messages from these, and js2js translates them.
JS_FOLDERS = (
    'js',
    'js/utils',
    'js/blocks',
    'js/turtleactions',
    'js/widgets',
    'js/js-export',
    'js/activity',
    'js/palette',
    'js/practiceLessons',
    'planet/js',
)

_ESCAPES = {
    'n': '\n',
    't': '\t',
    'r': '\r',
    '"': '"',
    '\\': '\\',
    "'": "'",
}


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
