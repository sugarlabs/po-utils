#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2015,16 - Walter Bender <walter@sugarlabs.org>
# This is for the .po file.
# How to use: script.py file-old.po file-new.po

# This script will mine an old po file for any untranslated strings in a new po file.

import os
import re
import sys
import codecs


def read_string(lines, i):
    """Return the text of the msgid or msgstr starting at lines[i],
    including any quoted continuation lines."""
    parts = [lines[i].split(' ', 1)[1].rstrip()[1:-1]]
    for line in lines[i + 1:]:
        if not line.startswith('"'):
            break
        parts.append(line.rstrip()[1:-1])
    return ''.join(parts)


def mine_from_po_to_po(oldfilename, newfilename, ignore_case):
    oldfd = codecs.open(oldfilename, "r", "UTF-8")
    newfd = codecs.open(newfilename, "r", "UTF-8")
    output = codecs.open('tmp.po', "w", "UTF-8")

    olddict = {}
    oldlines = oldfd.readlines()
    current_fuzzy = False
    for i, line in enumerate(oldlines):
        if line.startswith('#,'):
            current_fuzzy = 'fuzzy' in line
        elif not line.strip() or line.startswith('#~'):
            current_fuzzy = False  # the flag belonged to an earlier entry
        elif line.startswith('msgid '):
            key = read_string(oldlines, i)
        elif line.startswith('msgstr '):
            value = read_string(oldlines, i)
            if current_fuzzy or key == '' or value == '':  # fuzzy, header or untranslated
                current_fuzzy = False
                continue
            if ignore_case:
                olddict[key.lower()] = value
            else:
                olddict[key] = value
            current_fuzzy = False
        elif line.startswith('msgstr['):
            current_fuzzy = False

    newdict = {}
    lines = newfd.readlines()
    for i, line in enumerate(lines):
        msgstr_flag = False
        if line.startswith('msgid '):
            key = read_string(lines, i)
        if line.startswith('msgstr '):
            value = line.rstrip()[8:-1]
            continued = i + 1 < len(lines) and lines[i + 1].startswith('"')
            msgstr_flag = not continued

        if ignore_case:
            if msgstr_flag and value == '' and  key.lower() in olddict:
                print('found a match for %s' % (key))
                output.write('msgstr "%s"\n' % (olddict[key.lower()]))
            else:
                output.write(line);
        else:
            if msgstr_flag and value == '' and  key in olddict:
                output.write('msgstr "%s"\n' % (olddict[key]))
                print('found a match for %s' % (key))
            else:
                output.write(line);

    output.close()


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("po2po source target [ignorecase]")
    elif len(sys.argv) == 4:
        ini = mine_from_po_to_po(sys.argv[1], sys.argv[2], True)
        print("Finished")
    else:
        ini = mine_from_po_to_po(sys.argv[1], sys.argv[2], False)
        print("Finished")
