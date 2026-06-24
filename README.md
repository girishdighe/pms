# pms(Project Management Skill) — plain-text, Claude-native project management

`pms` is a tiny, dependency-free project-management tool that lives in your
terminal and in your AI coding assistant. Your work — todos, decisions,
deadlines, notes — is stored as plain Markdown files in a git repo, so it syncs
the way code does and is readable/editable by hand or on GitHub. No database, no
server, no web app.

It ships with two parts:

1. **`pm`** — a single-file Python CLI (standard library only) that manages the
   Markdown store: add/triage items, rank a focus list, track blockers, render a
   board, and print a daily digest.
2. **A Claude Code skill** (`skills/project-mgmt/`) that lets an AI assistant
   capture and recall your project state *during a conversation* — it proactively
   offers to log decisions/todos as they come up and opens each session with your
   top priorities.

> Why not a web PM app? Because the context already lives in your terminal and
> your AI chat. `pms` keeps project state where the work happens, version-controlled,
> with zero infrastructure.

## Install

Requires Python 3.8+ and git. No `pip install`.

```bash
git clone https://github.com/girishdighe/pms.git
ln -s "$PWD/pms/pm" /usr/local/bin/pm     # or any dir on your PATH
pm --help
```

Create a store anywhere (its own repo is recommended so it syncs independently):

```bash
mkdir my-work && cd my-work
pm init .            # scaffolds the store + a Claude session-start hook
git init && git add -A && git commit -m "init pm store"
```

`pm` finds its store via `$PM_HOME` → the nearest `.pmroot` ancestor → `~/argos-pm`.

## Quickstart

```bash
pm add "Ship the landing page" --priority high --due 2026-07-01 --tag web
pm add "Decided to use the Oracle free tier" --type decision
pm add "Investor demo" --type event --due 2026-07-05
pm focus            # the top 3 things to do now
pm board            # kanban by status
pm digest           # today: focus + overdue + due-soon + upcoming
```

## Commands

| Command | What it does |
|---|---|
| `pm add "title" [--type todo\|decision\|event\|note]` | create an item; `--due`, `--priority`, `--assignee`, `--tag`, `--link`, `--needs` |
| `pm focus [--n 3] [--assignee X \| --mine]` | rule-ranked top-N actionable todos (blocked excluded) |
| `pm block ID --by ID [--by ID]` / `pm unblock ID [--by ID]` | manage dependencies; auto-clear when blockers finish |
| `pm done ID` / `pm status ID <status>` | move a todo through `backlog→todo→in_progress→in_review→done→cancelled` |
| `pm board [--html]` | terminal kanban; `--html` writes `views/board.html` |
| `pm digest` | today's focus + overdue + due-soon + upcoming events + counts |
| `pm list [--status\|--assignee\|--tag\|--due-before\|--type\|--blocked\|--unblocked]` | filtered list |
| `pm show ID` · `pm log [--since]` · `pm search "term"` | inspect items / decision-event timeline / full-text search |
| `pm edit ID` | open the item in `$EDITOR` |
| `pm sync` | `git pull && git push` (stops on conflict) |
| `pm init [path]` | scaffold a new store + session hook |

### The focus score

`pm focus` ranks actionable todos deterministically:

```
score = priority (urgent=4..low=1) × 10
      + due bonus (overdue +20 · ≤3d +10 · ≤7d +5)
      + flow bonus (in_progress +8 · in_review +4)
blocked / backlog / done / cancelled are excluded
```

## Data format

One Markdown file per item, with frontmatter:

```markdown
---
id: PM-12
title: Ship the landing page
status: in_progress
priority: high
assignee: grd
due: 2026-07-01
created: 2026-06-24T12:30
updated: 2026-06-24T13:05
tags: [web]
links: [PM-9]
blocked_by: [PM-7]
---
Free-form notes and checklists.

- [x] copy
- [ ] deploy
```

Decisions/events/notes use a lighter frontmatter (`type`, `date`/`created`,
`tags`). Git history gives every item a second, tamper-proof timeline.

## Claude integration (the skill)

Copy `skills/project-mgmt/` into your Claude Code skills directory
(`~/.claude/skills/`). Then, during any session, Claude will:

- **Capture proactively (with a check):** when a decision is made, a todo
  surfaces, or a date is mentioned, it offers to log it — nothing saved without
  your `y`.
- **Recall on demand:** "what's left / what's due / what did we decide about X".
- **Open with a digest:** a `SessionStart` hook runs `pm digest`, so each session
  starts with your top 3.
- **Triage brain-dumps:** paste a mess; it splits into typed items, de-dupes
  against existing ones, and captures the batch.

## Sync

Plain git. Push your store repo to a private remote; collaborators clone it and
`pm sync` (or `git pull`/`push`). The tool and your data are separate repos — keep
the tool public, your data private.

## License

MIT — see [LICENSE](LICENSE).
