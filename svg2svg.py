#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>
# Convert tspan strings in an SVG from one language to another using a PO file.
# How to use: script.py svg-path po-file
# Outputs to svg-file_

import re
import sys
from xml.sax.saxutils import escape, unescape


def mine_svg_file(svg_filename, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            if line.startswith('msgid '):
                key = line[7:-2]
            elif line.startswith('msgstr ') and line[8:-2]:
                po_dict[key] = line[8:-2]

    def translate_span(match):
        original = match[2]
        key = unescape(original)
        translated = escape(po_dict[key]) if key in po_dict else original
        return match[1] + translated + match[3]

    output_filename = svg_filename.rsplit('.', 1)[0] + '_.svg'
    with open(svg_filename, encoding='utf-8') as svg_fd:
        with open(output_filename, 'w', encoding='utf-8') as output:
            for line in svg_fd:
                output.write(re.sub(
                    r'(<tspan\b[^>]*>)([^<]*)(</tspan>)',
                    translate_span,
                    line,
                ))


if __name__ == '__main__':
    mine_svg_file(sys.argv[1], sys.argv[2])
