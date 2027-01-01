#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2015,16 - Walter Bender <walter@sugarlabs.org>
# This is for the .po file.
# How to use: script.py file-old.po file-new.po

# This script will mine an old po file for any untranslated strings in a new
# po file.

import sys

from po_strings import escape, read_po, unescape


def mine_from_po_to_po(oldfilename, newfilename, ignore_case):
    translations = read_po(oldfilename)
    if ignore_case:
        translations = {key.lower(): value
                        for key, value in translations.items()}

    with open(newfilename, encoding='utf-8') as new_fd:
        lines = new_fd.readlines()

    output = []
    msgid = None
    msgstr_line = None
    msgstr = None
    msgstr_continued = False
    field = None

    def fill_entry():
        # Only an entry the new file leaves empty, and that the old file
        # already translated, is filled; anything the new file says itself is
        # kept as it is.
        if msgid is None or msgstr_line is None or msgstr_continued:
            return
        key = msgid.lower() if ignore_case else msgid
        if msgstr == '' and key in translations:
            output[msgstr_line] = 'msgstr "%s"\n' % escape(
                translations[key], '"')
            print('found a match for %s' % msgid)

    for line in lines:
        text = line.rstrip('\r\n')
        if text.startswith('msgid '):
            fill_entry()
            msgid = unescape(text[7:-1])
            msgstr_line = None
            msgstr = None
            msgstr_continued = False
            field = 'msgid'
        elif text.startswith('msgstr '):
            msgstr_line = len(output)
            msgstr = unescape(text[8:-1])
            msgstr_continued = False
            field = 'msgstr'
        elif text.startswith('"'):
            # A long message is written over several lines; the pieces have to
            # be joined or the entry is compared against a fragment of itself.
            if field == 'msgid':
                msgid = (msgid or '') + unescape(text[1:-1])
            elif field == 'msgstr':
                msgstr = (msgstr or '') + unescape(text[1:-1])
                msgstr_continued = True
        else:
            field = None
        output.append(line)

    fill_entry()

    with open('tmp.po', 'w', encoding='utf-8') as output_fd:
        output_fd.writelines(output)


if __name__ == '__main__':
    if len(sys.argv) < 3:
        print("po2po source target [ignorecase]")
    elif len(sys.argv) == 4:
        mine_from_po_to_po(sys.argv[1], sys.argv[2], True)
        print("Finished")
    else:
        mine_from_po_to_po(sys.argv[1], sys.argv[2], False)
        print("Finished")
