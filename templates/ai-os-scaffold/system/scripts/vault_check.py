#!/usr/bin/env python3
"""Check the whole vault. Run it before every commit. The same check runs on every pull request.

It fails on:
  - anything OKF's own validator reports as an error or a warning
  - a note with no header, except CLAUDE.md and the build inputs in blocks/ and built/
  - an index that does not match its notes, or a folder of notes with no index
  - a link to a section that does not exist

It only warns about:
  - a note over 20 KB, which may need a split. Raw sources and build inputs are
    left out, and so is a note whose header says `size_ok: <reason>`
  - a description over 200 characters
  - a `stale_after` date that has passed
  - a log.md that still holds an earlier month

    vault_check.py [VAULT]
"""

import argparse
import json
import os
import re
import subprocess
import sys
import unicodedata
from pathlib import Path
from urllib.parse import unquote

import vault_index as vi

SIZE_LIMIT = 20_000
DESCRIPTION_LIMIT = 200
BUILD_INPUTS = {"blocks", "built"}
RAW = {"raw", "sources"}
NO_INDEX_NEEDED = BUILD_INPUTS | {"raw", "scripts", "_meta"}
LINK = re.compile(r"(?<!!)\[[^\]]*\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")


class Report:
    def __init__(self, vault):
        self.vault, self.failures, self.warnings = vault, 0, 0

    def add(self, level, path, number, text):
        name = path.relative_to(self.vault).as_posix()
        if level == "error":
            self.failures += 1
        else:
            self.warnings += 1
        if os.environ.get("GITHUB_ACTIONS"):
            print(f"::{level} file={name},line={number}::{text}")
        else:
            print(f"{level}: {name}:{number}: {text}")


def anchors(text):
    """The section names a link can use, made the way GitHub makes them."""
    found, seen = set(re.findall(r'<a (?:id|name)="([^"]+)"', text)), {}
    for heading in re.findall(r"^#{1,6}\s+(.*?)\s*#*\s*$", without_code(text), re.M):
        heading = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", heading)
        slug = "".join(c for c in heading.lower() if c in "- " or in_section_name(c)).replace(" ", "-")
        count = seen.get(slug, 0)
        seen[slug] = count + 1
        found.add(f"{slug}-{count}" if count else slug)
    return found


def in_section_name(char):
    """Whether GitHub keeps this character: letters, marks, digits and underscores."""
    return unicodedata.category(char)[0] in "LM" or unicodedata.category(char) in ("Nd", "Pc")


def without_code(text):
    """The text with fenced blocks blanked out, so line numbers stay the same."""
    return re.sub(
        r"^(```|~~~).*?^\1[ \t]*$",
        lambda block: "\n" * block.group(0).count("\n"),
        text,
        flags=re.S | re.M,
    )


def check_okf(vault, report):
    validator = Path(__file__).with_name("okf_validate.py")
    run = subprocess.run(
        [sys.executable, str(validator), str(vault), "--json"], capture_output=True, text=True
    )
    if run.returncode not in (0, 1):
        sys.exit(f"okf_validate.py could not run: {run.stderr.strip()}")
    for finding in json.loads(run.stdout)["findings"]:
        path = vault / (finding.get("path") or "index.md")
        parts = path.relative_to(vault).parts
        code, text = finding["code"], f"{finding['code']} {finding['message']}"
        if code == "W120" and (path.name in vi.NOT_NOTES or BUILD_INPUTS & set(parts)):
            continue
        # A finding can quote the note, so a private note shows only the code.
        if path.is_file() and vi.is_private(vi.header(path)):
            text = f"{code} (details hidden, the note is private)"
        if code == "I201":
            report.add("warning", path, 1, text)
        elif finding["level"] in ("error", "warning"):
            report.add("error", path, finding.get("line") or 1, text)


def check_indexes(vault, report):
    built = set(vi.indexes(vault))
    for index in sorted(built):
        try:
            current = vi.build(index) == index.read_text(encoding="utf-8")
        except vi.IndexProblem as problem:
            report.add("error", index, 1, str(problem))
            continue
        if not current:
            report.add("error", index, 1, "the index is out of date. Run system/scripts/vault_index.py")
    for folder in sorted({path.parent for path in vi.markdown_files(vault)} - {vault}):
        if NO_INDEX_NEEDED & set(folder.relative_to(vault).parts):
            continue
        listers = [folder / "index.md", folder.with_suffix(".md")]
        folder_note = folder / f"{folder.name}.md"
        if not built & set(listers) and not folder_note.is_file():
            report.add("error", listers[0], 1, "this folder has notes but no built index")


def check_sections(vault, report):
    texts = {path: path.read_text(encoding="utf-8") for path in vi.markdown_files(vault)}
    known = {}
    for path, text in texts.items():
        if BUILD_INPUTS & set(path.relative_to(vault).parts):
            continue
        private = vi.is_private(vi.header(path))
        for number, content in enumerate(without_code(text).split("\n"), 1):
            for target in LINK.findall(re.sub(r"`[^`]*`", "", content)):
                name, _, section = unquote(target).partition("#")
                if not section or "://" in target:
                    continue
                file = path if not name else (vault / name[1:] if name[0] == "/" else path.parent / name)
                file = Path(os.path.normpath(file))
                if file not in texts:
                    continue  # A missing file is the validator's finding.
                if file not in known:
                    known[file] = anchors(texts[file])
                if section not in known[file]:
                    shown = "(hidden, the note is private)" if private else target
                    report.add("error", path, number, f"no such section: {shown}")


def check_size(vault, report):
    for path in vi.markdown_files(vault):
        parts, fields = set(path.relative_to(vault).parts), vi.header(path) or {}
        if BUILD_INPUTS & parts:
            continue
        size = path.stat().st_size
        if size > SIZE_LIMIT and not RAW & parts and not fields.get("size_ok"):
            report.add("warning", path, 1, f"{size / 1000:.0f} KB. Suggest a split; see system/conventions.md")
        length = len(fields.get("description") or "")
        if length > DESCRIPTION_LIMIT:
            report.add("warning", path, 1, f"the description has {length} characters; keep it under {DESCRIPTION_LIMIT}")
    log = vault / "log.md"
    if log.is_file():
        months = sorted(set(re.findall(r"^## (\d{4}-\d\d)-\d\d", log.read_text(encoding="utf-8"), re.M)))
        if len(months) > 1:
            report.add("warning", log, 1, f"move {', '.join(months[:-1])} to log/<yyyy_mm>.md")


def main():
    parser = argparse.ArgumentParser(description="Check the whole vault.")
    parser.add_argument("vault", nargs="?", type=Path, default=vi.VAULT)
    vault = parser.parse_args().vault.resolve()
    report = Report(vault)
    for check in (check_okf, check_indexes, check_sections, check_size):
        check(vault, report)
    print(f"{report.failures} problems, {report.warnings} warnings")
    return int(report.failures > 0)


if __name__ == "__main__":
    sys.exit(main())
