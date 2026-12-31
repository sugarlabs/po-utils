#!/usr/bin/env python
# -*- coding: utf-8 -*-

# Copyright (c) 2016-2026 Walter Bender

# This program is free software; you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation; either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program; if not, write to the Free Software
# Foundation, Inc., 51 Franklin St, Fifth Floor, Boston, MA
# 02110-1301  USA

# Create or update pot file based on js files.
# How to use: script.py js-path pot-file
# Outputs to pot-file_

import os
import re
import sys
import glob

js_list = []

js_trans_dict = {}  # //.TRANS:

js_line_numbers = []
js_line_numbers_dict = {}

# A call written with a template literal cannot be translated: the template is
# interpolated before _() sees it, so no POT entry could ever match at runtime.
# The calls are reported so an author learns the message was skipped.
TEMPLATE_RE = re.compile(r"""_\(\s*`""")

js_template_warnings = []

# The string can be on the line after _( so match on the whole file, not
# line by line.
TOKEN_RE = re.compile(
    r"""//\.TRANS:(?P<note>[^\n]*\n?)"""
    r"""|_\(\s*(?:"(?P<double>(?:[^"\\]|\\.)*)"|'(?P<single>(?:[^'\\]|\\.)*)')\s*\)"""
)

# Escapes that mean the same thing in a JS string and in a PO string.
PO_ESCAPES = {
    "n": "\n",
    "t": "\t",
    "r": "\r",
    '"': '"',
    "\\": "\\",
}


def po_escape(message):
    """Escape a message so it can be written inside a PO msgid.

    ``message`` is the text the JS string stands for, not the JS source of it,
    so a quote is escaped exactly once and the backslashes the source needed
    are already gone.
    """
    escaped = message.replace("\\", "\\\\")
    escaped = escaped.replace('"', '\\"')
    return escaped.replace("\n", "\\n").replace("\t", "\\t").replace("\r", "\\r")


def po_unescape(text):
    """Return the message a PO string body stands for.

    pot files store msgids with their PO escapes, so a msgid read back from a
    POT file has to be unescaped before it can be compared with the strings
    mined from the JS sources.
    """
    out = []
    index = 0
    while index < len(text):
        character = text[index]
        if character == "\\" and index + 1 < len(text):
            following = text[index + 1]
            if following in PO_ESCAPES:
                out.append(PO_ESCAPES[following])
            else:
                out.append(following)
            index += 2
            continue
        out.append(character)
        index += 1
    return "".join(out)


def mine_path(js_files, root_path):

    trans_note = []
    for path in js_files:
        basename = os.path.basename(path)
        with open(path, "r", encoding="utf-8") as js_fd:
            content = js_fd.read()

        for match in TEMPLATE_RE.finditer(content):
            count = content.count("\n", 0, match.start()) + 1
            line_number = "%s/%s:%d" % (root_path, basename, count)
            if not line_number in js_template_warnings:
                js_template_warnings.append(line_number)

        for match in TOKEN_RE.finditer(content):
            if match["note"] is not None:
                if not match["note"] in trans_note:
                    trans_note.append(match["note"])
                continue

            phrase = match["double"] if match["double"] is not None else match["single"]
            count = content.count("\n", 0, match.start()) + 1
            line_number = "%s/%s:%d" % (root_path, basename, count)
            if phrase in js_list:
                if not line_number in js_line_numbers_dict[phrase]:
                    js_line_numbers_dict[phrase].append(line_number)
            else:
                js_list.append(phrase)
                js_line_numbers_dict[phrase] = [line_number]

            if len(trans_note) > 0:
                if phrase in js_trans_dict:
                    for note in trans_note:
                        js_trans_dict[phrase].append(note)
                else:
                    js_trans_dict[phrase] = trans_note
                trans_note = []


def mine_js_files(js_pathname, pot_filename):

    # Read data from the existing POT file
    pot_fd = open(pot_filename, "r", encoding="utf-8")
    pot_list = []

    trans_note = []
    pot_trans_dict = {}  # //.TRANS:

    pot_line_numbers = []
    pot_line_numbers_dict = {}

    pot_header = ""
    end_of_header = False;

    for line in pot_fd:
        if line[0:2] == "#:":
            pot_line_numbers.append(line)
            end_of_header = True
        elif line[0:2] == "#.":
            trans_note.append(line)
            end_of_header = True
        elif line[0:5] == "msgid":
            key = line[7:-2]
            pot_list.append(key)

            if not key == "":
                end_of_header = True

            if len(trans_note) > 0:
                pot_trans_dict[key] = trans_note
                trans_note = []

            if len(pot_line_numbers) > 0:
                pot_line_numbers_dict[key] = pot_line_numbers
                pot_line_numbers = []

        if not end_of_header:
            pot_header += line
    
    js_files = glob.glob(os.path.join(js_pathname, "js", "*js"))
    print(js_files)
    mine_path(js_files, "js")

    js_files = glob.glob(os.path.join(js_pathname, "js/utils", "*js"))
    print(js_files)
    mine_path(js_files, "js/utils")

    js_files = glob.glob(os.path.join(js_pathname, "js/blocks", "*js"))
    print(js_files)
    mine_path(js_files, "js/blocks")

    js_files = glob.glob(os.path.join(js_pathname, "js/turtleactions", "*js"))
    print(js_files)
    mine_path(js_files, "js/turtleactions")

    js_files = glob.glob(os.path.join(js_pathname, "js/widgets", "*js"))
    print(js_files)
    mine_path(js_files, "js/widgets")

    js_files = glob.glob(os.path.join(js_pathname, "js/js-export", "*js"))
    print(js_files)
    mine_path(js_files, "js/js-export")

    js_files = glob.glob(os.path.join(js_pathname, "js/activity", "*js"))
    print(js_files)
    mine_path(js_files, "js/activity")

    js_files = glob.glob(os.path.join(js_pathname, "js/palette", "*js"))
    print(js_files)
    mine_path(js_files, "js/palette")

    js_files = glob.glob(os.path.join(js_pathname, "js/practiceLessons", "*js"))
    print(js_files)
    mine_path(js_files, "js/practiceLessons")

    js_files = glob.glob(os.path.join(js_pathname, "planet/js", "*js"))
    print(js_files)
    mine_path(js_files, "planet/js")

    rtp_files = glob.glob(os.path.join(js_pathname, "plugins", "*rtp"))
    print(rtp_files)
    mine_path(rtp_files, "plugins")

    for line_number in js_template_warnings:
        print(
            "js2pot: %s: _() is called with a template literal, so the message "
            "is skipped and cannot be translated; write it as a plain string "
            "with %%s and .replace" % line_number,
            file=sys.stderr,
        )

    output = open(pot_filename + "_", "w", encoding="utf-8")
    output.write(pot_header)
    
    for i in range(len(js_list)):
        for j in range(len(js_line_numbers_dict[js_list[i]])):
            output.write("#: %s\n" % (js_line_numbers_dict[js_list[i]][j]))

        if js_list[i] in js_trans_dict:
            for j in range(len(js_trans_dict[js_list[i]])):
                output.write("#. TRANS:%s" % (js_trans_dict[js_list[i]][j]))

        new_phrase = po_escape(po_unescape(js_list[i]))
        if len(new_phrase) > 0:
            output.write('msgid "%s"\nmsgstr ""\n\n' % (new_phrase))
        else:
            output.write("\n")

    # pot_list holds each msgid as it is written in the POT file, escapes and
    # all, while js_list holds the JS source between the quotes, so both sides
    # are unescaped before they are compared.
    mined_phrases = {po_unescape(phrase) for phrase in js_list}

    for i in range(len(pot_list)):
        # The header is an empty msgid; it is never an obsolete message.
        if pot_list[i] == "":
            continue

        if po_unescape(pot_list[i]) in mined_phrases:
            continue

        if pot_list[i] in pot_line_numbers_dict:
            for j in range(len(pot_line_numbers_dict[pot_list[i]])):
                output.write("%s" % (pot_line_numbers_dict[pot_list[i]][j]))

        if pot_list[i] in pot_trans_dict:
            for j in range(len(pot_trans_dict[pot_list[i]])):
                output.write("%s" % (pot_trans_dict[pot_list[i]][j]))

        output.write('#~ msgid "%s"\n#~ msgstr ""\n\n' % (pot_list[i]))

    output.close()

if __name__ == "__main__":
    arguments = sys.argv[1:]
    strict = "--strict" in arguments
    arguments = [argument for argument in arguments if argument != "--strict"]
    if len(arguments) != 2:
        print("usage is: python js2pot [--strict] project_path pot_path")
    else:
        ini = mine_js_files(arguments[0], arguments[1])
        if strict and len(js_template_warnings) > 0:
            sys.exit(1)
