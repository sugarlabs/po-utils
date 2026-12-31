#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2016 - Walter Bender <walter@sugarlabs.org>
# Convert tspan strings in an SVG from one language to another using a PO file.
# How to use: script.py svg-path po-file
# Outputs to svg-file_

from pathlib import Path
from xml.dom import Node, minidom
import sys

from po_strings import unescape


def mine_svg_file(svg_filename, po_filename):
    po_dict = {}
    with open(po_filename, encoding='utf-8') as po_fd:
        for line in po_fd:
            line = line.rstrip('\r\n')
            if line.startswith('msgid '):
                key = unescape(line[7:-1])
            elif line.startswith('msgstr ') and line[8:-1]:
                po_dict[key] = unescape(line[8:-1])

    # Parse before opening the output so malformed XML cannot leave a
    # partially translated file. DOM serialization escapes translated text.
    with open(svg_filename, encoding='utf-8') as source:
        document = minidom.parseString(source.read())
    try:
        for element in document.getElementsByTagName('*'):
            if element.localName != 'tspan':
                continue
            if element.namespaceURI not in (None, 'http://www.w3.org/2000/svg'):
                continue
            # Nested markup can carry styling or positioning. Translate only
            # text-only spans, never flatten a parent containing child elements.
            if not element.childNodes or any(
                child.nodeType not in (Node.TEXT_NODE, Node.CDATA_SECTION_NODE)
                for child in element.childNodes
            ):
                continue
            key = ''.join(child.data for child in element.childNodes)
            if key not in po_dict:
                continue
            for child in list(element.childNodes):
                element.removeChild(child)
                child.unlink()
            element.appendChild(document.createTextNode(po_dict[key]))

        output_path = Path(svg_filename).with_suffix('')
        output_path = output_path.with_name(output_path.name + '_.svg')
        output_path.write_bytes(document.toxml(encoding='utf-8'))
    finally:
        document.unlink()


if __name__ == '__main__':
    mine_svg_file(sys.argv[1], sys.argv[2])
