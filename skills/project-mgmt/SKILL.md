---
name: project-mgmt
description: Use throughout any work session to capture and recall project state — todos, decisions, demos/deadlines, and "remember this" notes — via the pm CLI over a git-synced Markdown store. Triggers proactively when a decision is made, a commitment/todo surfaces, a dated obligation is mentioned, or the user says "remember this"; and on recall requests ("what's left", "what's due", "what did we decide about X").
---

# Project Management

The `pm` CLI manages a git-synced Markdown store (todos/decisions/events/notes).
Always act through `pm` — never hand-edit IDs or timestamps. The store root is
resolved via $PM_HOME → nearest `.pmroot` → ~/argos-pm.

## 1. Proactive capture (with a check)

Watch the conversation for four signals. When you see one, PAUSE and offer to
capture. Save nothing without an explicit "y".

- **decision** ("let's go with X", "we'll defer Y") → `pm add "..." --type decision`
- **commitment/todo** ("we need to…", "next we should…", "don't forget…") → `pm add "..." --type todo`
- **dated obligation** ("demo on the 30th", "by Friday") → `pm add "..." --type event --due YYYY-MM-DD`
- **explicit "remember this"** → `pm add "..." --type note` (no check — the user asked)

Offer format:
```
⚡ Track these?
  • DECISION: <one line>
  • TODO: <one line>
  [y / edit / skip]
```
On "y", run one `pm add` per item. Link related items with `--link PM-NN`
(e.g. the new todo links the decision that spawned it). Confirm the new IDs.

## 2. Recall on demand

- "what's left / in progress" → `pm list --status <...>`
- "what's due / overdue" → `pm digest`
- "what did we decide about X" → `pm search "X"`, then `pm log`
- "show the board" → `pm board` (add `--html` to regenerate views/board.html)

Always answer from `pm` output, never from memory.

## 3. Session-start digest

A SessionStart hook runs `pm digest`. Open the session by relaying its output
(overdue / due-soon / upcoming demos + counts) before anything else.

## Cross-skill integration

When brainstorming/writing-plans finishes, offer to capture the resulting tasks
as todos (brainstorm → decide → track follow-ups).

## 4. Brain-dump triage

When the user pastes a brain dump / meeting notes / a wall of "stuff", or says
"triage this" / "sort this out":

1. **Parse** the dump into candidate items, each classified as one type:
   todo (an action), decision (a choice made), event (a dated commitment),
   or note (something to remember).
2. **De-dupe**: for each candidate, run `pm search "<key terms>"`. If a clear
   existing match turns up, flag it as a likely duplicate (don't re-add).
3. **Present** the batch for one check — grouped by type, each line one item,
   duplicates marked `(dup of PM-NN)`, dated items showing the date:
   ```
   From your dump — capture these?
   TODO:
     • wire SMTP before inviting Varun
     • (dup of PM-2) invite Varun
   DECISION:
     • use Oracle free tier for the shared host
   EVENT:
     • investor update — 2026-07-05
   [y / edit / skip]
   ```
4. On **y**, run one `pm add` per non-duplicate item, with `--type`, `--due` for
   events, `--priority` for todos when the dump implies urgency, and `--link`
   to connect related items. Report the new IDs.

Never auto-capture a brain dump without the check. Prefer fewer, well-formed
items over many noisy ones.
