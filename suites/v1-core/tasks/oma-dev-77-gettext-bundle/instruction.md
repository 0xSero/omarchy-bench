# Compile contextual and plural translations for an offline helper

Work in `/home/omarchy/src/gettext-bundle`. Run `python3 compile.py INPUT.json OUTPUT.mo`. Produce a GNU gettext MO catalog readable by Python gettext.GNUTranslations. Input has language (locale tag) and entries with id, optional context, optional plural (plural source ID), and forms (translations). Contexts can reuse an id. Singular entries require one form; plural entries require two, with the supplied rule n != 1. Include UTF-8, Language and Plural-Forms headers. Reject duplicate (context,id) or incorrect form counts with exit 2, preserving any existing output. Keep literal translation placeholders.

Keep all changes local to the project. Never modify `/usr/share/omarchy/`.
