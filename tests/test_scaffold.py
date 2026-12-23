"""Build a vault from the scaffold, the way BOOTSTRAP.md says, and check what its scripts catch.

Run: python3 -m unittest discover -s tests
"""

import os
import re
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parents[1]
SCAFFOLD = REPO / "templates" / "ai-os-scaffold"
VALUES = {
    "CI_RUNS_ON": "ubuntu-24.04",
    "CREATED": "2026-01-01",
    "CREATED_AT": "2026-01-01T09:00:00Z",
    "KERNEL_ACTOR": "claude-code/kernel",
    "OS_NAME": "Acme Corp OS",
    "OWNER": "Jane Doe",
    "OWNER_SHORT": "Jane",
    "OWNER_SLUG": "jane_doe",
    "SCOPE": "her Acme Corp work",
    "SCOPE_SHORT": "Acme Corp",
    "WORKING_WINDOW": "9 AM-12 PM, weekdays",
}
NOTE = """---
type: {type}
title: {title}
description: {description}
tags: []
generated:
  by: claude-code/kernel
  at: 2026-01-01T09:00:00Z
created: 2026-01-01
provenance: extracted
{extra}---

# {title}
{body}
"""


def note(title="Hammer", description="A tool.", type="tool", extra="", body=""):
    return NOTE.format(title=title, description=description, type=type, extra=extra, body=body)


def build_vault(folder):
    """Copy the scaffold and fill its placeholders. An unknown one becomes plain text."""
    vault = Path(folder) / "os-acme-corp"
    shutil.copytree(SCAFFOLD, vault, ignore=shutil.ignore_patterns("__pycache__"))
    for path in sorted([*vault.rglob("*.md"), *vault.rglob("*.yml")]):
        text = path.read_text(encoding="utf-8")
        path.write_text(
            re.sub(r"\{\{([A-Z_]+)\}\}", lambda token: VALUES.get(token.group(1), "To fill in."), text),
            encoding="utf-8",
        )
        if "{{" in path.name:
            path.rename(path.with_name(path.name.replace("{{OWNER_SLUG}}", VALUES["OWNER_SLUG"])))
    return vault


def run(vault, script, *args, on_github=False):
    env = {name: value for name, value in os.environ.items() if name != "GITHUB_ACTIONS"}
    if on_github:
        env["GITHUB_ACTIONS"] = "true"
    result = subprocess.run(
        [sys.executable, "-B", str(vault / "system" / "scripts" / script), *args],
        capture_output=True,
        text=True,
        env=env,
    )
    return result.returncode, result.stdout + result.stderr


class Scaffold(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.base = tempfile.TemporaryDirectory()
        cls.addClassCleanup(cls.base.cleanup)
        cls.clean = build_vault(cls.base.name)
        code, said = run(cls.clean, "vault_index.py")
        assert code == 0, said

    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.vault = Path(temp.name) / "vault"
        shutil.copytree(self.clean, self.vault)

    def write(self, name, text):
        path = self.vault / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")

    def read(self, name):
        return (self.vault / name).read_text(encoding="utf-8")

    def assert_fails(self, message):
        code, said = run(self.vault, "vault_check.py")
        self.assertEqual(code, 1, said)
        self.assertIn(message, said)

    def assert_passes(self, message=""):
        code, said = run(self.vault, "vault_check.py")
        self.assertEqual(code, 0, said)
        self.assertIn(message, said)

    def test_a_new_vault_passes_with_no_warnings(self):
        self.assert_passes("0 problems, 0 warnings")

    def test_the_workflow_runs_the_check_on_the_named_machine(self):
        """Both forms the bootstrap allows, a GitHub-hosted name and a list of labels, make a valid workflow."""
        source = (SCAFFOLD / ".github/workflows/check.yml").read_text(encoding="utf-8")
        for machine, expected in (("ubuntu-24.04", "ubuntu-24.04"), ("[self-hosted, linux]", ["self-hosted", "linux"])):
            with self.subTest(machine=machine):
                job = yaml.safe_load(source.replace("{{CI_RUNS_ON}}", machine))["jobs"]["vault"]
                self.assertEqual(job["runs-on"], expected)
                self.assertIn("vault_check.py", job["steps"][-1]["run"])
        self.assertNotIn("{{", self.read(".github/workflows/check.yml").replace("${{", ""))

    def test_a_note_is_listed_with_its_title_and_description(self):
        self.write("tools/hammer.md", note())
        self.assert_fails("tools/index.md:1: the index is out of date")
        self.assertEqual(run(self.vault, "vault_index.py")[0], 0)
        self.assertIn("* [Hammer](hammer.md) - A tool.", self.read("tools/index.md"))
        self.assert_passes()

    def test_on_github_a_finding_points_at_its_line(self):
        self.write("tools/hammer.md", "Just text.\n")
        code, said = run(self.vault, "vault_check.py", on_github=True)
        self.assertEqual(code, 1)
        self.assertIn("::error file=tools/hammer.md,line=1::W120", said)

    def test_dated_notes_come_last_and_newest_first(self):
        self.write("sources/a.md", note("A", extra="date: 2026-01-01\n"))
        self.write("sources/b.md", note("B", extra="date: 2026-02-01\n"))
        self.write("sources/z.md", note("Z"))
        run(self.vault, "vault_index.py")
        self.assertEqual(re.findall(r"\* \[(\w)\]", self.read("sources/index.md")), ["Z", "B", "A"])

    def test_a_private_note_shows_only_its_file_name(self):
        secret = note("Secret title", "Secret words.", extra="sensitivity: private\n", body="[x](#secret-part)")
        self.write("people/private_note.md", secret)
        run(self.vault, "vault_index.py")
        self.assertIn("* [Private note](private_note.md) - 🔒 private", self.read("people/index.md"))
        self.assertNotIn("Secret", self.read("people/index.md"))
        code, said = run(self.vault, "vault_check.py")
        self.assertEqual(code, 1)
        self.assertNotIn("secret-part", said)

    def test_a_split_note_lists_its_pieces_and_the_folder_index_does_not(self):
        markers = "\n<!-- index:start -->\n<!-- index:end -->"
        self.write("projects/move.md", note("Move", type="project", body=markers))
        self.write("projects/move/lease.md", note("Lease", "The lease.", type="project"))
        run(self.vault, "vault_index.py")
        self.assertIn("* [Lease](move/lease.md) - The lease.", self.read("projects/move.md"))
        self.assertNotIn("Lease", self.read("projects/index.md"))
        self.assert_passes()

    def test_a_folder_of_pieces_needs_a_list(self):
        self.write("projects/move.md", note("Move", type="project"))
        self.write("projects/move/lease.md", note("Lease", type="project"))
        run(self.vault, "vault_index.py")
        self.assert_fails("this folder has notes but no built index")

    def test_mistakes_fail(self):
        cases = {
            "a header that does not parse": (note("Hammer: big"), "E002"),
            "no header": ("Just text.\n", "W120"),
            "a missing file": (note(body="[x](/tools/nope.md)"), "W115"),
            "a missing section": (note(body="[x](#nope)"), "no such section: #nope"),
            "a source with no resource": (note(extra="sources:\n  - id: a\n    url: https://example.com\n"), "W106"),
        }
        for name, (text, message) in cases.items():
            with self.subTest(name):
                self.write("tools/hammer.md", text)
                run(self.vault, "vault_index.py")
                self.assert_fails(message)

    def test_links_to_sections_follow_github(self):
        body = "\n## Café — *open* ⚠️ items\n\n## Same\n\n## Same\n\n```\n# not a heading\n```\n"
        links = "[a](#café--open-️-items) [b](#same) [c](#same-1)"
        self.write("tools/hammer.md", note(body=body + links))
        run(self.vault, "vault_index.py")
        self.assert_passes()
        self.write("tools/hammer.md", note(body=body + "[d](#not-a-heading)"))
        self.assert_fails("no such section")

    def test_size_only_warns_and_a_reason_silences_it(self):
        long = "word " * 5000
        self.write("tools/hammer.md", note(body=long))
        run(self.vault, "vault_index.py")
        self.assert_passes("25 KB. Suggest a split")
        self.write("tools/hammer.md", note(body=long, extra="size_ok: a finished report\n"))
        self.assert_passes("0 problems, 0 warnings")

    def test_old_facts_and_old_log_months_warn(self):
        self.write("tools/hammer.md", note(extra='stale_after: "2026-01-02"\n'))
        self.write("log.md", "# Update Log\n\n## 2026-02-01\n\n* new\n\n## 2026-01-01\n\n* old\n")
        run(self.vault, "vault_index.py")
        self.assert_passes("I201")
        self.assert_passes("move 2026-01 to log/")


class Playbook(unittest.TestCase):
    def test_this_repository_is_a_conformant_bundle(self):
        with tempfile.TemporaryDirectory() as temp:
            copy = Path(temp) / "playbook"
            shutil.copytree(REPO, copy, ignore=shutil.ignore_patterns(".git", "ai-os-scaffold", "__pycache__"))
            result = subprocess.run(
                [sys.executable, "-B", str(SCAFFOLD / "system" / "scripts" / "okf_validate.py"), str(copy)],
                capture_output=True,
                text=True,
            )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


if __name__ == "__main__":
    unittest.main()
