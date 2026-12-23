---
type: reference
title: OKF v0.3 ↔ AI OS mapping
description: How the AI OS vault standard maps onto Open Knowledge Format v0.3 - fields, structure, moving an older vault, and splitting a big note.
tags: [reference, okf]
generated:
  by: claude-code/kernel
  at: 2026-12-23T03:07:59Z
created: 2026-06-16
provenance: extracted
---

# OKF v0.3 ↔ AI OS mapping

The canonical reference for how the AI OS vault standard maps onto **OKF (Open Knowledge Format) v0.3**,
Google Cloud's open, vendor-neutral standard for representing knowledge as plain markdown + YAML
frontmatter. Every AI OS vault is an OKF v0.3 knowledge bundle.

- Spec: <https://github.com/open-knowledge-format/open-knowledge-format> (read `SPEC.md`).
- OKF is intentionally minimal: a directory of markdown files, a non-empty `type` per note, and two
  reserved filenames. Everything else is guidance, and consumers must tolerate what they don't recognise.

## Conformance bar (OKF §11) — the whole thing

A bundle is conformant if every frontmatter block parses as a YAML mapping, and the reserved files `index.md` and
`log.md` follow their structure (§8 / §9). A `.md` file with no frontmatter, or no `type`, is simply not a concept.

The vault standard asks for more, and `system/scripts/vault_check.py` enforces it: every note has a header, every
link and section exists, every source names a `resource`, and every index matches its notes.

## Frontmatter mapping

| AI OS field | OKF v0.3 field | Notes |
|---|---|---|
| `type` | `type` (**required**) | The one hard conformance rule. Our values: person, organization, tool, project, epic, task, meeting, meeting-transcript, meeting-source, source, daily, system, moc, reference. |
| `title` | `title` (recommended) | Human display name. **Required in our use**, because filenames are slugs. |
| `description` | `description` (recommended) | One-sentence preview. |
| `generated` | `generated` (**replaces v0.1 `timestamp`**) | `by` is an actor, `at` an ISO 8601 datetime with an explicit UTC offset. Set both on a meaningful edit. |
| `tags` | `tags` (recommended) | Lowercase `snake_case`; registered in `_meta/taxonomy.md`. |
| `status` | `status` | OKF lifecycle **only**: `draft` / `stable` / `deprecated`; absent means stable. |
| `stage` | extension | This vault's own lifecycle vocabulary (`backlog`, `in-progress`, `blocked`, `done`, `retired`), moved out of `status` in the v0.2 migration so the OKF field keeps its OKF meaning. A `retired` note also carries `status: deprecated`. |
| `verified` | `verified` | Optional confirmation events, each `{ by, at }`. Drives OKF's trust tiers. |
| `superseded_by` | `superseded_by` | Path to the note that replaces a deprecated one. |
| `stale_after` | `stale_after` | Optional ISO 8601 datetime after which content should be re-checked. |
| `sources` | `sources` (**replaces the v0.1 `# Citations` body list**) | Each entry needs a `resource`; `id` lets a claim cite it with a `[^id]` footnote. |
| `resource` | `resource` (recommended) | Canonical URI, where the note maps to one. |
| `created` | extension | Immutable date first created. OKF preserves unknown keys. |
| `provenance` | extension | `extracted` / `inferred` / `to-confirm`. |

**Actors** (`generated.by`, `verified[].by`) follow OKF §7: `<producer>/<version>` for an agent or tool,
`human:<id>` for a person, `process:<id>` for an automated job. The `human:` prefix is how a consumer
tells human-reviewed content apart from machine-produced content, so never use it for the latter.

**Timestamps** are ISO 8601 datetimes with an explicit offset (`2026-06-30T14:00:00Z`). A bare date is a
v0.1 leftover.

## Structure mapping

| AI OS | OKF | Notes |
|---|---|---|
| Filenames = `snake_case` slugs | (free) | Avoids spaces in link paths. |
| Folders = lowercase | (free) | Matches OKF's example bundles. |
| Links = `[Text](/folder/slug.md)` | bundle-relative links (§6) | Leading-slash, absolute from bundle root. OKF accepts relative links too. |
| per-folder `index.md` | `index.md` (§8) | Progressive-disclosure listing, **no frontmatter** — except the **root** `index.md`, whose frontmatter is `okf_version: "0.3"`, `title` and `description`. |
| root `log.md` | `log.md` (§9) | Date-grouped change history, newest first; `**Update**` / `**Creation**` / `**Deprecation**` prefixes. No frontmatter. |
| `# Overview` / `# Schema` / `# Examples` | conventional headings (§4) | Used where they apply. `# Citations` is retired in favour of the `sources` field. |
| `AGENTS.md` | concept document | The kernel operating contract. Carries frontmatter like any note. |
| `CLAUDE.md` | excluded | Bundle tooling: a one-line `@AGENTS.md` import shim, so it cannot carry frontmatter and is not checked. |
| `system/dream.md` | concept document | The vault's own consolidation procedure. |
| `.obsidian/`, `.trash/` | excluded | Display config and local-only prune quarantine. |

## Migrating a vault

**Pre-OKF → OKF.** The [dream pass](../templates/ai-os-scaffold/system/dream.md) carries the mechanical,
information-preserving migration: rename files to slugs + lowercase folders, add `title`, rewrite
`[[wikilinks]]` into bundle-relative markdown links, add `index.md`/`log.md`, and validate conformance.

**v0.1 → v0.2.** The dream pass lists the steps under "v0.1 → v0.2 leftovers".

**v0.2 → v0.3.** Work on a branch, in this order:

1. Copy `system/scripts/` and `.github/workflows/check.yml` from the scaffold. In the workflow, replace `{{CI_RUNS_ON}}`
   with the machine that runs it (`BOOTSTRAP.md`, section 4).
2. Bring `AGENTS.md`, `system/conventions.md`, `system/dream.md`, `system/os_manifesto.md` and `README.md` in line with
   the scaffold. Keep the vault's own local rules.
3. Give the root `index.md` `okf_version: "0.3"`, a `title` and a `description`.
4. Run `vault_check.py`. Typical findings: a header value with an unquoted colon, `url` in `sources` where OKF needs
   `resource`, footnotes with no matching source, and links to sections that were renamed.
5. Put the two marker lines in every `index.md` in place of its typed list, and run `vault_index.py`. First check that
   each fact in a typed line is also in its note. Shorten descriptions over 200 characters.
6. Split `log.md` by month, then each note over 20 KB, as below.
7. Trim `home.md` to what each note is for, then run a dream pass.

## Splitting a big note

The shape is in the scaffold's `system/conventions.md`, under "Split notes". To do it safely:

1. List the note's headings with their sizes. Decide what is true **now**, which stays, and what is history, evidence or
   a separate subject, which moves. Agree the pieces with the owner.
2. Move whole sections, word for word, and keep each heading's text, so its section link keeps working.
3. Point every link to a moved section, in the whole vault, at its new file.
4. Give each piece the footnotes and `sources` entries it uses, and repeat any privacy line.
5. Prove nothing was lost: compare every line of the old note with the new files, ignoring link targets and heading
   levels.
6. Run `vault_index.py` and `vault_check.py`. Then link the first mention of a person or tool in each piece, because the
   old note linked it only once.
