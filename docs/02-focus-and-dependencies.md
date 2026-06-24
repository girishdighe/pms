# pm focus + dependencies — Design Spec

**Date:** 2026-06-24
**Status:** Approved design (pre-implementation)
**Builds on:** the native PM system (`~/argos-pm`, `pmlib.py`). See
`2026-06-24-native-project-management-design.md`.
**Tracked as:** PM-6 (focus) + PM-7 (dependencies) in the store; decision PM-5.

## Problem

A todo list grows into noise. The user needs the system to (a) collapse the
backlog to the **3 things to do now**, and (b) stop recommending work that is
actually waiting on something else. Without dependencies, a "focus" view lies —
it surfaces tasks blocked on Varun or on another task.

## Goals

- `pm focus` prints a deterministic, rule-ranked **top-3** of actionable todos.
- Blocked work is excluded from focus automatically and re-surfaces when freed.
- The day opens with the top 3 (session-start digest gains a focus line).
- Everything stays in the existing dependency-free `pmlib` + git-synced markdown.

## Non-Goals (YAGNI)

- No Claude-judged ranking in the CLI core (focus must run unattended in the
  hook). Conversational re-reasoning over the ranking is a free skill-layer
  behavior, not a CLI feature.
- No cycle detection. A dependency cycle is allowed to exist; both items simply
  stay out of focus (harmless).
- No estimates/velocity/recurring/epics (later features).

## Decisions

| Decision | Choice |
|---|---|
| Ranking | **Rule-based score in the CLI** (deterministic, hook-safe) |
| Dependency model | **`blocked_by` list + auto-clear** (blocked = any target not done/cancelled) |
| Focus eligibility | statuses `todo`/`in_progress`/`in_review`; **backlog excluded**; blocked excluded |
| Default count | 3 (`--n` override) |
| Assignee | all by default; `--assignee X` / `--mine` to narrow |
| Cycles | allowed to exist; not detected; stay out of focus |

## Data Model

New optional frontmatter field on **todos**:

```yaml
blocked_by: [PM-7]      # list of item IDs this task waits on
```

`blocked_by` is normalized to a list by the existing `load_item` step. A todo is
**blocked** when `is_blocked(store, item)` is true:

```
blocked = any(b in store AND store[b].status not in {done, cancelled}
              for b in item.blocked_by)
```

A `blocked_by` id that does not resolve to an existing item is ignored (a missing
target cannot block).

## Focus Score

Computed in `pmlib.focus_score(item, today)`:

```
priority_score = {urgent:4, high:3, medium:2, low:1}[priority] * 10   # default medium
due_bonus      = 20 if due < today
                 10 if today <= due <= today+3
                  5 if today <  due <= today+7
                  0 otherwise / no due
flow_bonus     = 8 if status == in_progress
                 4 if status == in_review
                 0 if status == todo
score = priority_score + due_bonus + flow_bonus
```

`focus(store, n=3, assignee=None, today=None)`:
1. take todos with status in {todo, in_progress, in_review}
2. drop blocked ones (`is_blocked`)
3. if `assignee`, keep only matching
4. sort by score desc, then `created` asc, then id
5. return top `n`, plus counts: total eligible, blocked count, backlog count

## Commands

```
pm focus [--n N] [--assignee X | --mine]
    🎯 Focus (top 3 of <eligible>)
    1. PM-7  [high · in_progress]  <title>
    2. PM-6  [high]                <title>
    3. PM-2  [med · due 7d]        <title>
    ⛔ <k> blocked (PM-8 ← PM-6,PM-7)   ·   📦 <m> in backlog
    (--mine is shorthand for --assignee grd)

pm block PM-8 --by PM-6 [--by PM-7]   append blocker ids to blocked_by
pm unblock PM-8 [--by PM-6]           remove one blocker; omit --by to clear all
pm add "..." --needs PM-6 [--needs PM-7]   set blocked_by at creation
pm list --blocked | --unblocked       new filters
```

### Integration with existing views
- **`pm board`**: blocked todos get a `⛔ ` prefix on their cell; layout otherwise unchanged.
- **`pm digest`** (session-start hook): adds one line `🎯 Focus: PM-7, PM-6, PM-2`
  (top-3 ids) above the counts.
- **`pm done`**: if the completed item is still blocked, print
  `⚠️ <id> was still blocked by <ids>` but proceed (never hard-block the user).

## Error Handling

- `pm block`/`unblock`/`--needs` with an unknown target id → error
  `no such item: <id>`, nothing written.
- Self-block (`PM-8 --by PM-8`) → rejected with an error.
- Dangling `blocked_by` target (item deleted) → ignored by `is_blocked`
  (cannot block); focus never wedges.
- Writes atomic (existing `atomic_write`); `blocked_by` round-trips via existing
  list serialization + `load_item` normalization.

## Public API additions to `pmlib.py`

```python
is_blocked(store, item) -> bool
focus_score(item, today=None) -> int
focus(store, n=3, assignee=None, today=None) -> dict
    # {"items": [...top n...], "eligible": int, "blocked": [...], "backlog": int}
add_blockers(store, item_id, blocker_ids) -> Path     # validates, appends
remove_blockers(store, item_id, blocker_ids=None) -> Path   # None = clear all
```
`add_item` gains a `needs=None` kwarg (list) → writes `blocked_by`.
`list_items` gains `blocked=None` (True/False) filter.
`digest` result gains `"focus": [ids]`.

## Testing

stdlib `unittest`, new `tests/test_focus.py` + `tests/test_blockers.py`:
- score: each priority tier; overdue / ≤3d / ≤7d / none due bonuses; in_progress
  & in_review flow bonus; tie-break by created then id
- eligibility: backlog/done/cancelled excluded; blocked excluded
- `focus` returns exactly N; `--assignee` filter; counts (eligible/blocked/backlog)
- auto-clear: marking the blocker done frees the dependent
- dangling target ignored; self-block rejected; unknown target errors
- `add_blockers`/`remove_blockers` round-trip (append, remove one, clear all)
- `list_items(blocked=True/False)`; board `⛔` marker; digest focus line

## Open Questions

None — approved across all three sections.
