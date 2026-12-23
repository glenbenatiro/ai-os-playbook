---
type: documentation
title: BOOTSTRAP - set up the AI OS on a fresh machine
description: The procedure an agent follows to stand up the knowledge layer from scratch on a new machine.
tags: [documentation, bootstrap]
generated:
  by: claude-code/kernel
  at: 2026-12-23T03:07:59Z
created: 2026-06-11
provenance: extracted
---

# BOOTSTRAP — set up the AI OS on a fresh machine

This is the procedure an agent (e.g. Claude Code) follows to stand up your knowledge layer from scratch
on a new machine or VPS. A human runs steps 0–1; the agent does the rest when told "set up my AI OS from
the playbook."

> 🔒 If you version your vaults, keep them private. Each vault holds private operating context (people,
> decisions, working detail). Create remotes with `gh repo create … --private`. This playbook is
> shareable; the vaults it produces usually are not.

> 📦 Each vault is an [Open Knowledge Format (OKF)](https://github.com/open-knowledge-format/open-knowledge-format)
> v0.3 knowledge bundle — plain markdown + YAML frontmatter, `snake_case` slug filenames in lowercase
> folders, bundle-relative markdown links, and `index.md`/`log.md` reserved files. See
> `references/okf_mapping.md`.

> 🧩 Each vault is self-contained. Once scaffolded it depends on nothing in this repository, so it can be
> handed to another person or machine whole.

> 🏠 Every vault lives at `~/Projects/personal/os-<context>/`, and the personal OS is `os-<your-name>`, as in `os-jane`. A vault never goes inside a context folder, and its repo is the private `os-<context>` in your personal account, never in a client's organization. A context folder or a client's organization may be handed over to the client one day, and the vault must not go with it. Nothing in a context folder or its repos names the vault; only the user-level `CLAUDE.md` points at it.

---

## 0. Prerequisites (human)

1. Install your agent CLI (e.g. Claude Code).
2. Create `~/Projects/personal/` and clone this playbook into it. The playbook and every vault live under `personal/`. Each context's project repos go in their own folder beside it, `~/Projects/<context>/`:
   ```bash
   mkdir -p ~/Projects/personal && cd ~/Projects/personal
   git clone <ai-os-playbook remote> ai-os-playbook
   ```
3. From `~/Projects/`, start the agent and say: "Set up my AI OS from the playbook."

---

## 1. Pick the machine profile (the agent asks, human answers)

| Profile | When | Folder shape |
|---|---|---|
| Multi-context personal | one machine serving several contexts/clients | `~/Projects/<context>/` per context for its project repos, each with a folder `AGENTS.md`; one vault per context at `~/Projects/personal/os-<context>/`, plus `os-<your-name>/` |
| Dedicated single-context box | a machine provisioned for one context | project repos sit directly under `~/Projects/`; that context's vault at `~/Projects/personal/os-<context>/`, plus `os-<your-name>/` if it belongs on this machine |

Ask the human: which profile, which context(s) live here, and each context's working window + one-line
description. Capture answers — they fill the placeholders below.

---

## 2. Scaffold procedure (the agent)

For each AI OS to create (the personal OS, and one per context on this machine):

1. Copy the scaffold:
   ```bash
   cp -r ~/Projects/personal/ai-os-playbook/templates/ai-os-scaffold ~/Projects/personal/os-<name>
   ```
   (`<name>` is the context, as in `os-acme-corp`; the personal OS is `os-<your-name>`, as in `os-jane`. Never put a vault inside a context folder.)
2. Rename the owner seed note: `people/{{OWNER_SLUG}}.md` → `people/<owner_slug>.md` (snake_case, e.g.
   `people/jane_doe.md`).
3. Fill placeholders in every file (see the table in §4 — the fill sweeps all `*.md`, including
   `AGENTS.md`). Replace `{{...}}` tokens; delete placeholder lines that don't apply (e.g. the privacy
   rule for a single-party context). The scaffold ships `AGENTS.md` as the canonical kernel contract and
   a `CLAUDE.md` holding the single line `@AGENTS.md`, so Claude Code imports the same rules.
4. Write the folder rules (context folders only) from `templates/client-AGENTS.md` to `~/Projects/<context>/AGENTS.md`, and put a one-line `CLAUDE.md` (`@AGENTS.md`) beside it. The folder rules hold nothing private and never mention the vault, because the folder may be handed over; only the user-level `CLAUDE.md` points at vaults.
5. Seed real content: create `organizations/<org_slug>.md`, fill the owner note, and stub the known
   project subfolders under `projects/`. Link them from `home.md`. Then build the indexes and check the vault (needs Python 3 with
   PyYAML: `pip install pyyaml`):
   ```bash
   cd ~/Projects/personal/os-<name> && python3 system/scripts/vault_index.py && python3 system/scripts/vault_check.py
   ```
6. Initialize git (private remote, if versioning):
   ```bash
   cd ~/Projects/personal/os-<name> && git init && git add -A   # commit only when you approve
   # always --private, and always in your personal account, never a client's organization:
   gh repo create <your-username>/os-<name> --private --source=. --remote=origin --push
   ```

Then, once:

7. Write the user config `~/.claude/CLAUDE.md` from `templates/user-CLAUDE.md` (fill the engagements table for the contexts on this machine, naming each context's vault; keep the generic routing rule verbatim).
8. Run a first dream pass per vault to validate links and generate `_insights.md`.

---

## 3. Verify

- Each `~/Projects/personal/os-<...>/` vault has `AGENTS.md` (plus the one-line `CLAUDE.md` shim), `system/`, `home.md`, the root `index.md` (with `okf_version: "0.3"`), `log.md`, `_meta/taxonomy.md`, `.obsidian/`.
- No vault sits inside a context folder, and every vault's remote is a private repo in your personal account (`gh repo view --json visibility` says `PRIVATE`).
- `python3 <vault>/system/scripts/vault_check.py` reports 0 problems, and the `check` workflow is green on its first pull request.
- From a context folder, ask the agent a context question. It should consult `~/Projects/personal/os-<context>/` without being told the path (the generic routing rule in `~/.claude/CLAUDE.md`).
- The dream pass runs, quarantines (never deletes), and writes `_insights.md` + a report.

---

## 4. Placeholder reference

Tokens used across the templates. Fill per AI OS:

| Token | Meaning | Example |
|---|---|---|
| `{{OWNER}}` | Owner full name | `Jane Doe` |
| `{{OWNER_SHORT}}` | First name / short ref | `Jane` |
| `{{OWNER_SLUG}}` | Owner name as a `snake_case` slug (owner note filename) | `jane_doe` |
| `{{OWNER_ROLE}}` | Role | `automation engineer` |
| `{{LOCATION}}` | Base location | `Anytown` |
| `{{EMAIL}}` | Contact email | `you@example.com` |
| `{{OS_NAME}}` | Display name of the OS | `Acme Corp OS` |
| `{{PERSONAL_OS}}` | Personal OS folder and repo name, used in `user-CLAUDE.md` | `os-jane` |
| `{{SCOPE}}` / `{{SCOPE_SHORT}}` | What this OS covers | `your Acme Corp work` / `Acme Corp` |
| `{{CLIENT_NAME}}` | Context/org name | `Acme Corp` |
| `{{CLIENT_DESCRIPTION}}` | One-liner about the context | _(from intake)_ |
| `{{WORKING_WINDOW}}` | Working hours for this context | `9 AM–12 PM, weekdays` |
| `{{ENGAGEMENT}}` | Engagement type | `Part-time` |
| `{{HISTORY_NOTE}}` | History with the context | _(from intake)_ |
| `{{ORG_EXAMPLES}}` / `{{ORG_LINKS}}` | Org notes for `CLAUDE.md` / `home.md` | `[Acme Corp](/organizations/acme_corp.md)` |
| `{{TOOL_LINKS}}` | Initial tool links for `home.md` | `[Claude](/tools/claude.md) · [n8n](/tools/n8n.md)` |
| `{{CREATED}}` | Today's ISO date | `2026-01-01` |
| `{{CREATED_AT}}` | Today as an ISO 8601 UTC datetime (`date -u +%Y-%m-%dT%H:%M:%SZ`) | `2026-01-01T00:00:00Z` |
| `{{KERNEL_ACTOR}}` | The agent that maintains the vault, as `<tool>/<version>` | `claude-code/kernel` |
| `{{CI_RUNS_ON}}` | The machine that runs the vault's check, in `.github/workflows/check.yml`. A private repo on a GitHub-hosted machine uses the account's free minutes. A self-hosted runner does not, but use one only for a private repo | `ubuntu-24.04`, or `[self-hosted, linux]` with your runner's own labels |
| `{{PRIVACY_RULE}}` | Privacy boundary text (CLAUDE.md rule 11) | see §5 |
| `{{PRINCIPLE_PRIVACY}}` | Privacy principle (Manifesto) | see §5 |
| `{{TAXONOMY_PRIVACY}}` | Privacy tags block (taxonomy) | see §5 |
| `{{OWNER_BIO}}`, `{{WORKING_NOTES}}`, `{{HOW_I_WORK}}` | Owner-note body | _(from intake)_ |
| `{{WORK_FROM_HOME_NOTE}}`, `{{ENGAGEMENTS_TABLE}}` | user-CLAUDE.md fields | _(machine-specific)_ |

## 5. Privacy variants

- Multi-party context (a shared brain is possible — e.g. a client reached via an agency, where some
  knowledge could one day feed a shared team brain):
  - `{{PRIVACY_RULE}}` → "Keep shareable context knowledge separable from personal items. Tag sensitive
    notes `personal`; write specs/decisions so they could feed a shared brain without leakage. When in
    doubt, ask before surfacing a personal item into a shareable context."
  - `{{PRINCIPLE_PRIVACY}}` → "Private by default; designed to share a layer. Keep shareable knowledge
    separable from personal items (see the privacy rule in [Conventions](/system/conventions.md))."
  - `{{TAXONOMY_PRIVACY}}` → `- shareable — could be exported to a shared brain.` /
    `- personal — owner-specific; never feeds a shared brain.`
- Single-party context / personal OS (no shared brain): set `{{PRIVACY_RULE}}` → "This vault is private
  to you; no shared-brain boundary applies." Drop the principle and taxonomy privacy block (or leave a
  one-line "n/a — single-party").

---

## 6. Schedule the Dream skill (optional, when ready)

Wire a recurring deep-clean with the `/schedule` skill (cloud routine) or a local cron, e.g. a weekly
unattended pass per vault:

> `/schedule` → new routine → weekly → prompt: "Run the dream pass in `~/Projects/personal/os-<context>/system/dream.md`, unattended"

Start with one vault, review the first real run's report, then expand. Unattended runs only quarantine
to `.trash/` — they never delete — so they're safe to leave running.
