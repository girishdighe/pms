# Native Project Management System — Design Spec

**Date:** 2026-06-24
**Status:** Approved design (pre-implementation)
**Owner:** @girishdighe (with @varun-godambe as second user)

## Problem

Project/todo tracking today lives in scattered Markdown files and Notes. A
heavyweight web PM app (Plane was trialed and removed) fights the actual
workflow: it lives in a separate tab, the context lives elsewhere, and Claude
cannot see or act on it. We want project management that lives *inside the
conversation with Claude*, where Claude already has full context — so that
while building, debugging, or discussing business, todos/decisions/deadlines
get captured and recalled naturally, with reliable timestamps, and nothing is
forgotten.

## Goals

- PM state lives where the work happens (the Claude conversation), not a separate app.
- Claude proactively offers to capture todos/decisions/events while we work,
  and recalls them on demand from real data (never from memory).
- Deadlines, demos, and overdue items surface automatically at session start.
- Data is plain files, synced via git the same way code is (no server, no
  always-on host, no Postgres).
- The machinery is **portable**: build once, reuse in any project. Argos is
  just the first store.

## Non-Goals (YAGNI)

- No web server, no database, no always-on hosting.
- No real-time push notifications / background daemon (Claude only acts in-session).
- No interactive TUI app (may add `pm board --live` later if the lack is felt).
- No multi-tenant / permissions model — two trusted users syncing via git.

## Key Decisions

| Decision | Choice | Why |
|---|---|---|
| Users & sync | Me + Varun, **via git** | Both clone the repo; sync = `git pull/push`. |
| Storage | **File-based, not Postgres** | A live DB can't travel through git and would conflict. Files are diffable, hand-editable, and get a free commit-history timeline. |
| Format | **Hybrid**: Markdown source of truth + generated views | Human-readable/editable source; board/digest generated on demand. |
| Capture style | **Proactive, with a check** | Claude offers capture at natural moments; nothing saves without a `y`. |
| Reminders | **Session-aware digest** | Surfaces at session start via a hook; no background pinging. |
| Scope | **Everything, dedicated repo** (`argos-pm`) | Argos dev + business + demos + notes, separate from code history. |
| ID prefix | **`PM-`** | Neutral; tracks business too, not only Argos code. |
| `board.html` | **gitignored** | Regenerated locally with `pm board --html`; keeps repo clean. |
| Engine | **Skill + tiny dependency-free `pm` CLI** | Deterministic work (parse/dates/render/IDs) is code; judgment (when/how to capture) is the skill. |
| Portability | Skill at user level; CLI resolves store dynamically | Build once, reuse in any project via `pm init`. |

## Architecture

Two cooperating pieces:

1. **`pm` CLI** — a single dependency-free Python 3 file (stdlib only). Does all
   *deterministic* work: allocate IDs, stamp timestamps, parse frontmatter,
   render the terminal board, generate `board.html`, compute the digest, list/
   search/log, scaffold stores. It is the **only writer of IDs and timestamps**,
   so IDs never collide and timestamps are always real. Read paths are just
   files — any `.md` can be hand-edited and `pm` re-reads from disk every time.

2. **`project-mgmt` skill** — installed at user level
   (`~/.claude/skills/project-mgmt/`), available in every Claude session. Teaches
   Claude the *judgment* work: when to offer capture, how to phrase it, how to
   link related items, and how to recall on demand. Capture actions shell out to
   `pm add`.

**Sync layer:** git. `pm` never touches git except the optional `pm sync`
convenience wrapper.

**Digest delivery:** a SessionStart hook in the store repo's
`.claude/settings.json` runs `pm digest` and injects the result into Claude's
context at session start.

### Repo layout (a "pm store")

```
argos-pm/                  (its own git repo; store #1)
├── todos/                 one file per work item   (todos/PM-12.md)
├── decisions/             timestamped decision log (decisions/2026-06-24-<slug>.md)
├── events/                demos, deadlines         (events/2026-06-30-<slug>.md)
├── notes/                 free-form "remember this"(notes/2026-06-24-<slug>.md)
├── views/
│   └── board.html         generated kanban (gitignored)
├── pm                     the CLI (single Python file, no deps)
├── counter.txt            last-used ID number (for PM-NN)
├── .pmroot                marker file used for store resolution
├── .gitignore             ignores views/board.html
└── .claude/
    ├── skills/project-mgmt/  (optional per-repo copy; canonical is user-level)
    └── settings.json         SessionStart hook → `pm digest`
```

## Data Formats

**Todo** (`todos/PM-12.md`):
```markdown
---
id: PM-12
title: Move PM system onto shared host
status: in_progress        # backlog|todo|in_progress|in_review|done|cancelled
priority: high             # low|medium|high|urgent
assignee: grd              # grd|varun|both
due: 2026-07-01            # optional (YYYY-MM-DD)
created: 2026-06-24T12:30
updated: 2026-06-24T13:05
tags: [infra, plane]
links: [PM-09]             # related items / decisions
---
Free-form body / notes.

- [x] delete Plane
- [ ] write the skill
```

**Decision** (`decisions/2026-06-24-md-not-postgres.md`):
```markdown
---
id: PM-9            # shares the PM-NN sequence
type: decision
date: 2026-06-24T12:30
tags: [architecture]
links: [PM-12]
---
**Decision:** Store PM data as git-synced Markdown, not Postgres.
**Context:** A live DB can't sync through git and would conflict.
```

**Event** (`events/2026-06-30-fluidprism-demo.md`): frontmatter `id`, `type:
event`, `date` (the event date), `who`, `tags`, `links`; body = what it is.

**Note** (`notes/2026-06-24-smtp-gotcha.md`): frontmatter `id`, `type: note`,
`created`, `tags`; body = the thing to remember.

All files carry a real timestamp; git history provides a second, tamper-proof
timeline.

## `pm` CLI Commands

```
pm init                       scaffold a store in the current repo (dirs, counter.txt,
                              .pmroot, .gitignore, .claude/settings.json hook)

pm add "title" [--type todo|decision|event|note]
              [--due 2026-07-01] [--priority high]
              [--assignee grd|varun|both] [--tag infra] [--link PM-09]
   → creates the file with next PM-NN id + timestamps; prints the path

pm done PM-12                 status=done, stamp updated
pm status PM-12 in_review     set any status
pm edit PM-12                 open the file in $EDITOR (fallback: nano)

pm board                      terminal kanban (columns by status)
pm board --html               regenerate views/board.html
pm digest                     today's overdue / due-soon / upcoming events + counts
pm list [--status todo] [--assignee varun] [--tag infra] [--due-before 2026-07-01]
pm show PM-12                 pretty-print one item
pm log [--since 2026-06-01]   decision/event timeline, newest first
pm search "smtp"              grep across all items
pm sync                       git pull && git push (stops on conflict; never auto-resolves)
```

### Store resolution

`pm` locates its store in this order:
1. `$PM_HOME` environment variable, if set.
2. Walk up from the current directory to find a `.pmroot` marker file.
3. Fall back to `~/argos-pm`.

So `pm` operates on whichever project's store is active.

## Skill Behavior

The `project-mgmt` skill defines three behaviors.

**1. Proactive capture (with a check).** Claude watches for four signals and
offers capture. Nothing is saved without an explicit `y`:
- **decision** ("let's go with X", "we'll defer Y") → `decision`
- **commitment/todo** ("we need to…", "next we should…", "don't forget…") → `todo`
- **dated obligation** ("demo on the 30th", "by Friday") → `event`
- **explicit "remember this"** → `note` (no check needed — user asked)

On `y`, Claude shells out to `pm add ...` per item and auto-links related items
(e.g. the new todo links the decision that spawned it).

Example:
```
me: ...we'll move it to Oracle later, after the demo.
Claude: ⚡ Track these?
  • DECISION: defer shared host until after FluidPrism demo
  • EVENT: FluidPrism demo — needs a date?
  • TODO: migrate argos-pm to Oracle host
  [y / edit / skip]
```

**2. Recall on demand.** "What's left / what's due / what did we decide about X"
→ Claude runs `pm list` / `pm log` / `pm search` and answers from real data.

**3. Session-start digest.** SessionStart hook runs `pm digest`; Claude opens the
session with overdue / due-soon / upcoming demos + counts.

**Cross-skill integration.** When the brainstorming skill finishes (spec + plan),
Claude offers to capture the resulting tasks as todos — chaining
*brainstorm → decide → track the follow-ups*.

## Portability

- **Skill at user level** (`~/.claude/skills/project-mgmt/`) → available in every
  session, any repo.
- **`pm init`** scaffolds a new store in any repo (dirs, counter, `.pmroot`,
  `.gitignore`, and that repo's SessionStart hook). "Make this project tracked"
  = `pm init` + `git commit`.
- **Dynamic store resolution** (above) means one CLI serves many stores.
- Argos is store #1; the same machinery drops into any future project.

Initial rollout: the SessionStart digest hook is wired into **`argos-pm` only**.
Other repos opt in via `pm init`.

## Error Handling

- Malformed frontmatter on read → reported by filename and skipped; board/digest
  never crash.
- Unknown status/priority → warned, shown in an "uncategorized" column rather
  than dropped.
- `pm sync` surfaces git conflicts plainly and stops; never auto-resolves.
  (One file per item makes conflicts rare and human-readable.)
- All writes are atomic (temp file + `os.rename`) so an interrupted `pm` never
  corrupts a file.

## Testing

`tests/` with stdlib `unittest` (no external deps, `python -m unittest`):
- ID allocation / no collision across types
- Frontmatter parse round-trip (write → read → equal)
- Digest date math (overdue / due-soon / today boundary cases)
- Board grouping by status (incl. uncategorized)
- Malformed-file resilience (skip + report, no crash)
- `pm init` scaffolding (creates expected tree + hook)
- Atomic write (interrupted write leaves original intact)

## Open Questions

None — design approved across all four sections.
