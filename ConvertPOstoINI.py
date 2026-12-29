#!/usr/bin/env python
# -*- coding: utf-8 -*-
# 2014 - Ignacio Rodríguez <ignacio@sugarlabs.org>
# Convert all *.po files to ini, and put all in one
# How to use: python script.py

import os

from ConvertPOtoINI import convert_po_to_ini

print("Saving to myini.ini")

try:
    os.remove("myini.ini")
except:
    pass

dirlist = os.listdir(".")
final_ini = ""
if "en.po" in dirlist:
    dirlist.remove("en.po")
    dirlist.insert(0, "en.po")

total = 0
for fil_e in dirlist:
    if fil_e[-3:] == ".po":
        try:
            txt = convert_po_to_ini(fil_e)
            total += 1
            print("Successfully converted %s." % fil_e)
        except:
            print("Error with %s." % fil_e)
            continue

        section = txt[0]
        if txt[1] == "en":
            # convert_po_to_ini() leaves the section header off the
            # English file, which is fine on its own but makes the
            # combined file unreadable: every English key would sit
            # before the first section and no INI parser accepts that.
            section = "[en]\n" + section
        final_ini += section + "\n"
        print(fil_e)

if not total:
    print("No PO or POT files to convert.")
    exit()
text_n = open("myini.ini", "w")
text_n.write(final_ini)
text_n.close()
