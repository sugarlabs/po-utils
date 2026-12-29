#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>
# Convert tspan strings in an SVG from one language to another using a PO file.
# How to use: script.py svg-path po-file
# Outputs to svg-file_

import re
import sys

from po_strings import unescape


def mine_svg_file(svg_filename, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            if line.startswith('msgid '):
                key = unescape(line[7:-2])
            elif line.startswith('msgstr ') and line[8:-2]:
                po_dict[key] = unescape(line[8:-2])

    output_filename = svg_filename.rsplit('.', 1)[0] + '_.svg'
    with open(svg_filename, encoding='utf-8') as svg_fd:
        with open(output_filename, 'w', encoding='utf-8') as output:
            for line in svg_fd:
                output.write(re.sub(
                    r'(<tspan\b[^>]*>)([^<]*)(</tspan>)',
                    lambda match: match[1] + po_dict.get(match[2], match[2]) + match[3],
                    line,
                ))


if __name__ == '__main__':
    mine_svg_file(sys.argv[1], sys.argv[2])
