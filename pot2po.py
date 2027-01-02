#!/usr/bin/env python -*- coding: utf-8 -*- 2015, 16 - Walter Bender
#<walter@sugarlabs.org> Makes sure po files have all the strings found
#in a pot file.

# How to use: script.py pot-file po-file (optional second po file to be used
# for #TRANS help, e.g., add Spanish to Aymara strings.

# Outputs to po-file.po_

import argparse
import os
import re
import sys


class UnsupportedEntryError(Exception):
    """A POT or PO entry that this reader cannot carry through to the output."""


def check_entries_supported(filename):
    """Refuse a file whose entries would be lost or mangled by the line-based reader.

    Wrapped strings are joined back into one line by join_continuations(), but a
    plural entry is not: the msgid_plural line is read as if it were a msgid and
    loses its first characters, and the msgstr[n] lines are dropped. The script
    would still write an output file and exit 0, so stop before anything is
    written instead.
    """
    with open(filename, "r", encoding="utf-8") as fd:
        for number, line in enumerate(fd, 1):
            stripped = line.strip()
            if stripped.startswith(("msgid_plural", "#~ msgid_plural", "#~msgid_plural")):
                raise UnsupportedEntryError(
                    "%s:%d: plural entries are not supported yet (msgid_plural)"
                    % (filename, number)
                )
            if stripped.startswith(("msgstr[", "#~ msgstr[", "#~msgstr[")):
                raise UnsupportedEntryError(
                    "%s:%d: plural entries are not supported yet (msgstr[n])"
                    % (filename, number)
                )


_STRING_KEYWORDS = ("msgid ", "msgstr ", "#~ msgid ", "#~ msgstr ")

_QUOTE_ESCAPED_TWICE = re.compile(r'(?<!\\)\\\\"')


def repair_quotes(line):
    r"""Turn \\" back into \".

    Some old entries have their quotes escaped twice.  gettext rejects the whole
    file because of them, and they never match the message in the POT file.
    """
    if not line.startswith(_STRING_KEYWORDS):
        return line
    # Leave the closing quote alone: a message can end with a backslash.
    text, quote, end = line.rpartition('"')
    return _QUOTE_ESCAPED_TWICE.sub(r'\\"', text) + quote + end


def join_continuations(lines):
    """Put multi-line entries back on one line.

    A long msgid or msgstr is written as the keyword, then one or more quoted
    continuation lines.  The rest of this script reads one line per keyword,
    so the continuation lines used to be dropped and the translation was lost.
    """
    joined = []
    in_header = True
    for line in lines:
        text = line.rstrip("\n")
        if text.startswith('msgid ') and text[7:-1]:
            in_header = False
        if (
            not in_header
            and text.startswith('"')
            and joined
            and joined[-1].startswith(_STRING_KEYWORDS)
        ):
            previous = joined[-1].rstrip("\n")
            joined[-1] = previous[:-1] + text[1:] + "\n"
        else:
            joined.append(line)
    return joined


def recover_translations(pot_list, po_dict, po_comment_dict):
    """Reuse a translation when only the spaces around its message changed.

    "Note:" and "Note: " are different msgids, so a message that gained or lost
    an outer space came back untranslated while its translation was left behind
    as obsolete.  Give the translation the new outer spaces, and keep the
    comments and flags it had.
    """
    translated = {}
    for key, value in po_dict.items():
        if key.strip(" ") and value.strip(" "):
            translated.setdefault(key.strip(" "), key)

    for key in pot_list:
        text = key.strip(" ")
        if po_dict.get(key) or text not in translated:
            continue
        old_key = translated[text]
        before, after = key.split(text, 1)
        po_dict[key] = before + po_dict[old_key].strip(" ") + after
        if old_key in po_comment_dict:
            comments = po_comment_dict.setdefault(key, [])
            comments += [c for c in po_comment_dict[old_key] if c not in comments]


def convert_pot_to_po(pot_filename, po_filename, trans_filename):
    # Read data from the existing POT file
    pot_fd = open(pot_filename, "r", encoding="utf-8")
    pot_list = []
    pot_plural_dict = {}
    pot_plural_forms = {}

    trans_note = []
    pot_trans_dict = {}  # //.TRANS

    line_numbers = []
    pot_line_numbers_dict = {}

    for line in join_continuations(pot_fd):
        if line[0:2] == "#:":
            line_numbers.append(line)
        elif line[0:2] == "#.":
            trans_note.append(line)
        elif line.startswith("msgid_plural "):
            pot_plural_dict[key] = line[14:-2]
        elif line.startswith("msgstr["):
            idx = line[7:line.index("]")]
            pot_plural_forms.setdefault(key, []).append(idx)
        elif line.startswith("msgid "):
            key = line[7:-2]
            pot_list.append(key)

            if len(trans_note) > 0:
                pot_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                pot_line_numbers_dict[key] = line_numbers
                line_numbers = []

    pot_fd.close()

    # Read data from the trans file
    if trans_filename == "":
        trans_dict = {}
    else:
        trans_fd = open(trans_filename, "r", encoding="utf-8")

        trans_dict = {}

        for line in join_continuations(trans_fd):
            if line[0:2] == "#:":
                continue
            elif line[0:2] == "#.":
                continue
            elif line.startswith("msgid "):
                key = line[7:-2]
            elif line.startswith("msgstr "):
                trans_dict[key] = line[8:-2]

        trans_fd.close()

    po_fd = open(po_filename, "r", encoding="utf-8")
    po_dict = {}
    po_plural_dict = {}
    po_plural_translations = {}
    po_header = "msgid \"\"\nmsgstr \"\"\n"

    # Comments about the file itself (title, translators, a flag) go above the
    # header entry.  gettext rejects a file that has them after its msgstr.
    header_comments = []

    trans_note = []
    po_trans_dict = {}  # //.TRANS

    line_numbers = []
    po_line_numbers_dict = {}

    # Translator comments, flags and previous msgids belong to the entry under
    # them.  They used to be dropped, so a fuzzy translation came back as final
    # and the translator's note was lost.
    po_comment_dict = {}
    entry_comments = []

    end_of_header = False;
    header_started = False
    key = ""

    for line in join_continuations(po_fd):
        line = repair_quotes(line)
        if line[0:2] == "#:":
            line_numbers.append(line)
        elif line[0:2] == "#.":
            if header_started:
                end_of_header = True
                trans_note.append(line)
            else:
                header_comments.append(line)
        elif line[0:1] == "#" and line[0:2] not in ("#:", "#.") and not line.startswith("#~"):
            # A translator comment, a flag such as "#, fuzzy", or a previous
            # msgid ("#| msgid ...") for the entry that follows.
            if header_started:
                entry_comments.append(line)
            elif not end_of_header:
                header_comments.append(line)
        elif line[0:1] == '"' and not end_of_header:
            # More header text follows, so the comments above this line were
            # written inside the header by an earlier run.  Move them back up.
            header_comments += entry_comments
            entry_comments = []
        elif line.startswith("msgid_plural "):
            po_plural_dict[key] = line[14:-2]
        elif line.startswith("#~msgid_plural "):
            po_plural_dict[key] = line[16:-2]
        elif line.startswith("#~ msgid_plural "):
            po_plural_dict[key] = line[17:-2]
        elif line.startswith("msgid "):
            key = line[7:-2]
            if key != "":
                end_of_header = True
        elif line.startswith("#~msgid "):
            key = line[9:-2]
            if key != "":
                end_of_header = True
        elif line.startswith("#~ msgid "):
            key = line[10:-2]
            if key != "":
                end_of_header = True
        elif line.startswith("msgstr["):
            if key == "":
                continue
            idx, _, rest = line[7:].partition("] ")
            value = rest[1:-2]
            po_plural_translations.setdefault(key, {})[idx] = value

            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []
        elif line.startswith("#~msgstr["):
            if key == "":
                continue
            idx, _, rest = line[9:].partition("] ")
            value = rest[1:-2]
            forms = po_plural_translations.setdefault(key, {})
            forms[idx] = forms.get(idx) or value

            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []
        elif line.startswith("#~ msgstr["):
            if key == "":
                continue
            idx, _, rest = line[10:].partition("] ")
            value = rest[1:-2]
            forms = po_plural_translations.setdefault(key, {})
            forms[idx] = forms.get(idx) or value

            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []
        elif line.startswith("msgstr "):
            if key == "":
                header_started = True
                entry_comments = []
                continue

            value = line[8:-2]
            po_dict[key] = value

            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []
        elif line.startswith("#~msgstr "):
            if key == "":
                continue
            value = line[10:-2]
            # An old copy of a message must not replace the translation in use.
            po_dict[key] = po_dict.get(key) or value
            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []
        elif line.startswith("#~ msgstr "):
            if key == "":
                continue
            value = line[11:-2]
            po_dict[key] = po_dict.get(key) or value

            if len(trans_note) > 0:
                po_trans_dict[key] = trans_note
                trans_note = []

            if len(line_numbers) > 0:
                po_line_numbers_dict[key] = line_numbers
                line_numbers = []

            if len(entry_comments) > 0:
                po_comment_dict[key] = entry_comments
                entry_comments = []

        # References and extracted comments belong to the entry below them,
        # not to the header: they are collected above and written out again
        # with that entry, so copying them here duplicates them.  The same goes
        # for translator comments and flags.
        if (
            not (end_of_header or line[0:5] == "msgid")
            and (line[0:1] != "#" or line.startswith("#~"))
        ):
            po_header += line

    po_fd.close()

    recover_translations(pot_list, po_dict, po_comment_dict)

    output = open(po_filename + "_", "w", encoding="utf-8")
    output.write("".join(header_comments))
    output.write(po_header)

    for i in range(len(pot_list)):
        if pot_list[i] == "":
            continue

        if pot_list[i] in pot_line_numbers_dict:
            for j in range(len(pot_line_numbers_dict[pot_list[i]])):
                output.write("%s" % (pot_line_numbers_dict[pot_list[i]][j]))

        if pot_list[i] in pot_trans_dict:
            for j in range(len(pot_trans_dict[pot_list[i]])):
                output.write("%s" % (pot_trans_dict[pot_list[i]][j]))

        if pot_list[i] in trans_dict:
            output.write("#. TRANS: %s\n" % (trans_dict[pot_list[i]]))

        if pot_list[i] in po_comment_dict:
            for j in range(len(po_comment_dict[pot_list[i]])):
                output.write("%s" % (po_comment_dict[pot_list[i]][j]))

        if pot_list[i] in pot_plural_dict:
            output.write('msgid "%s"\nmsgid_plural "%s"\n' % (pot_list[i], pot_plural_dict[pot_list[i]]))
            po_forms = po_plural_translations.get(pot_list[i], {})
            indices = pot_plural_forms.get(pot_list[i], sorted(po_forms.keys()) or ["0", "1"])
            for idx in indices:
                output.write('msgstr[%s] "%s"\n' % (idx, po_forms.get(idx, "")))
            output.write("\n")
        elif pot_list[i] in po_dict:
            output.write('msgid "%s"\nmsgstr "%s"\n\n' % (pot_list[i], po_dict[pot_list[i]]))
        else:
            output.write('msgid "%s"\nmsgstr ""\n\n' % (pot_list[i]))

    obsolete_phrases = list(po_dict.keys()) + [
        p for p in po_plural_translations if p not in po_dict
    ]
    for phrase in obsolete_phrases:
        if not phrase in pot_list:
            if phrase in po_line_numbers_dict:
                for j in range(len(po_line_numbers_dict[phrase])):
                    output.write("%s" % (po_line_numbers_dict[phrase][j]))

            if phrase in po_trans_dict:
                for j in range(len(po_trans_dict[phrase])):
                    output.write("%s" % (po_trans_dict[phrase][j]))

            if phrase in trans_dict:
                output.write("#. TRANS: %s\n" % (trans_dict[phrase]))

            if phrase in po_comment_dict:
                for j in range(len(po_comment_dict[phrase])):
                    output.write("%s" % (po_comment_dict[phrase][j]))

            if phrase in po_plural_dict:
                output.write(
                    '#~ msgid "%s"\n#~ msgid_plural "%s"\n' % (phrase, po_plural_dict[phrase])
                )
                for idx, val in sorted(po_plural_translations.get(phrase, {}).items()):
                    output.write('#~ msgstr[%s] "%s"\n' % (idx, val))
                output.write("\n")
            else:
                output.write('#~ msgid "%s"\n#~ msgstr "%s"\n\n' % (phrase, po_dict[phrase]))

    output.close()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Update PO files from POT.")
    parser.add_argument("pot", type=str, help="path to pot file")
    parser.add_argument("po", type=str, help="path to po file")
    parser.add_argument("--trans", type=str, default="", help="po file to use for trans notes")
    args = parser.parse_args()

    try:
        convert_pot_to_po(args.pot, args.po, args.trans)
    except UnsupportedEntryError as error:
        sys.stderr.write("pot2po: %s\n" % (error))
        sys.stderr.write(
            "pot2po: no output written. Plural entries cannot be carried over yet.\n"
        )
        sys.exit(1)
