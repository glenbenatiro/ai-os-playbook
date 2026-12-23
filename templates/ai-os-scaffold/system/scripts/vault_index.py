#!/usr/bin/env python3
"""Build every index in the vault from the notes it lists.

An index is the list between two marker lines:

    <!-- index:start -->
    <!-- index:end -->

It can sit in two places, and lists the notes in one folder:

  folder/index.md   lists the notes in folder/, and the note of each subfolder
                    that has one, such as meetings/<slug>/<slug>.md
  folder/note.md    (or log.md) lists the pieces of a split note, in folder/note/

Each line comes from the note's own `title` and `description`. Notes without a
`date` come first, by title. Dated notes follow, newest first. A note marked
`sensitivity: private` gets a neutral line made from its file name.

    vault_index.py [VAULT]            write the indexes
    vault_index.py [VAULT] --check    write nothing; exit 1 if one is out of date
"""

import argparse
import re
import sys
from pathlib import Path

try:
    import yaml
except ImportError:
    sys.exit("This script needs PyYAML. Install it with: pip install pyyaml")

START, END = "<!-- index:start -->", "<!-- index:end -->"
RESERVED = {"index.md", "log.md"}
NOT_NOTES = {"CLAUDE.md"}
VAULT = Path(__file__).resolve().parents[2]


class IndexProblem(Exception):
    """An index that cannot be built."""


def markdown_files(vault):
    """Every .md file in the vault. Folders that start with a dot are not part of it."""
    for path in sorted(vault.rglob("*.md")):
        if not any(part.startswith(".") for part in path.relative_to(vault).parts):
            yield path


def header(path):
    """The note's header as a dict of strings, or None when it has none that parses."""
    match = re.match(r"---\n(.*?)\n---(?:\n|\Z)", path.read_text(encoding="utf-8"), re.S)
    if not match:
        return None
    try:
        fields = yaml.load(match.group(1), Loader=yaml.BaseLoader)
    except yaml.YAMLError:
        return None
    return fields if isinstance(fields, dict) else None


def is_private(fields):
    return bool(fields) and fields.get("sensitivity") == "private"


def pieces_folder(path):
    """The folder an index lists: its own for index.md, the one beside a split note."""
    return path.parent if path.name == "index.md" else path.with_suffix("")


def listed_notes(index):
    """The notes that belong in this index, in order."""
    folder = pieces_folder(index)
    if not folder.is_dir():
        raise IndexProblem(f"there is no folder {folder.name}/ beside it to list")
    notes = []
    for path in folder.iterdir():
        if path.name.startswith("."):
            continue
        if path.is_dir():
            # A split note's folder is listed by the note beside it, not here.
            path = path / f"{path.name}.md"
            if not path.is_file() or path.parent.with_suffix(".md").is_file():
                continue
        elif path.suffix != ".md" or path.name in RESERVED | NOT_NOTES:
            continue
        fields = header(path)
        if fields is None:
            raise IndexProblem(f"{path.relative_to(folder).as_posix()} has no header that parses")
        if not is_private(fields) and not (fields.get("title") and fields.get("description")):
            raise IndexProblem(f"{path.relative_to(folder).as_posix()} needs a title and a description")
        notes.append((path, fields))
    notes.sort(key=lambda note: (note[1].get("title") or note[0].stem).casefold())
    dated = [note for note in notes if note[1].get("date")]
    dated.sort(key=lambda note: note[1]["date"], reverse=True)
    return [note for note in notes if not note[1].get("date")] + dated


def line(index, path, fields):
    link = path.relative_to(index.parent).as_posix()
    if is_private(fields):
        words = path.stem.replace("_", " ")
        return f"* [{words[0].upper() + words[1:]}]({link}) - 🔒 private; open only when the owner raises the topic."
    return f"* [{fields['title']}]({link}) - {fields['description']}"


def build(index):
    """The full text the index file should have."""
    text = index.read_text(encoding="utf-8")
    lines = text.split("\n")
    if lines.count(START) != 1 or lines.count(END) != 1 or lines.index(START) > lines.index(END):
        raise IndexProblem("it needs one start marker and, after it, one end marker")
    notes = [line(index, path, fields) for path, fields in listed_notes(index)]
    body = ["", *(notes or ["_Nothing here yet._"]), ""]
    return "\n".join(lines[: lines.index(START) + 1] + body + lines[lines.index(END) :])


def indexes(vault):
    """Every file that carries a marker on a line of its own."""
    for path in markdown_files(vault):
        lines = path.read_text(encoding="utf-8").split("\n")
        if START in lines or END in lines:
            yield path


def main():
    parser = argparse.ArgumentParser(description="Build every index in the vault.")
    parser.add_argument("vault", nargs="?", type=Path, default=VAULT)
    parser.add_argument("--check", action="store_true", help="write nothing; exit 1 if one is out of date")
    args = parser.parse_args()
    failed = False
    for index in indexes(args.vault):
        name = index.relative_to(args.vault).as_posix()
        try:
            text = build(index)
        except IndexProblem as problem:
            print(f"{name}: {problem}", file=sys.stderr)
            failed = True
            continue
        if text == index.read_text(encoding="utf-8"):
            continue
        if args.check:
            print(f"{name}: out of date. Run system/scripts/vault_index.py", file=sys.stderr)
            failed = True
        else:
            index.write_text(text, encoding="utf-8")
            print(f"wrote {name}")
    return int(failed)


if __name__ == "__main__":
    sys.exit(main())
