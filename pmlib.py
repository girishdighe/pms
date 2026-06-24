#!/usr/bin/env python3
"""pm — dependency-free Markdown project management. Standard library only."""
import os
from pathlib import Path

TYPE_DIRS = {"todo": "todos", "decision": "decisions", "event": "events", "note": "notes"}
STATUSES = ["backlog", "todo", "in_progress", "in_review", "done", "cancelled"]
PRIORITIES = ["low", "medium", "high", "urgent"]
CLOSED = {"done", "cancelled"}


def find_store(start=None):
    """Resolve the active store: $PM_HOME, else nearest .pmroot ancestor, else ~/argos-pm."""
    env = os.environ.get("PM_HOME")
    if env:
        return Path(env).expanduser().resolve()
    cur = Path(start or Path.cwd()).resolve()
    for d in [cur, *cur.parents]:
        if (d / ".pmroot").exists():
            return d
    return (Path.home() / "argos-pm").resolve()


import tempfile


def atomic_write(path, text):
    path = Path(path)
    fd, tmp = tempfile.mkstemp(dir=str(path.parent), prefix=".tmp_")
    try:
        with os.fdopen(fd, "w") as f:
            f.write(text)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def read_counter(store):
    raw = (Path(store) / "counter.txt").read_text().strip() or "0"
    return int(raw)


def write_counter(store, n):
    atomic_write(Path(store) / "counter.txt", str(n) + "\n")


def next_id(store):
    n = read_counter(store) + 1
    write_counter(store, n)
    return f"PM-{n}"


def _parse_scalar(v):
    v = v.strip()
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        if not inner:
            return []
        return [x.strip() for x in inner.split(",") if x.strip()]
    return v


def parse_frontmatter(text):
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        raise ValueError("missing frontmatter opening '---'")
    meta = {}
    i = 1
    while i < len(lines) and lines[i].strip() != "---":
        line = lines[i]
        if line.strip() and ":" in line:
            key, _, val = line.partition(":")
            meta[key.strip()] = _parse_scalar(val)
        i += 1
    if i >= len(lines):
        raise ValueError("missing frontmatter closing '---'")
    body = "\n".join(lines[i + 1:])
    return meta, body


def dump_frontmatter(meta, body):
    out = ["---"]
    for k, v in meta.items():
        if isinstance(v, list):
            out.append(f"{k}: [{', '.join(str(x) for x in v)}]")
        else:
            out.append(f"{k}: {v}")
    out.append("---")
    out.append("")
    out.append(body.rstrip() + "\n")
    return "\n".join(out)


import re


def slugify(text):
    s = re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")
    return s[:50] or "item"


def load_item(path):
    path = Path(path)
    meta, body = parse_frontmatter(path.read_text())
    if "id" not in meta:
        raise ValueError(f"{path.name}: missing 'id'")
    item = dict(meta)
    for field in ("tags", "links", "blocked_by"):
        if field in item and not isinstance(item[field], list):
            item[field] = [item[field]] if item[field] else []
    item["_body"] = body
    item["_path"] = path
    return item


def iter_items(store, types=None):
    store = Path(store)
    dirs = [TYPE_DIRS[t] for t in types] if types else list(TYPE_DIRS.values())
    items, errors = [], []
    for d in dirs:
        for p in sorted((store / d).glob("*.md")):
            try:
                items.append(load_item(p))
            except ValueError as e:
                msg = str(e)
                errors.append(msg if msg.startswith(p.name) else f"{p.name}: {msg}")
    return items, errors


from datetime import datetime, date, timedelta


def _ts(now=None):
    now = now or datetime.now()
    return now.strftime("%Y-%m-%dT%H:%M")


def add_item(store, title, type="todo", due=None, priority="medium",
             assignee="grd", tags=None, links=None, needs=None, now=None):
    store = Path(store)
    if type not in TYPE_DIRS:
        raise ValueError(f"unknown type: {type}")
    item_id = next_id(store)
    ts = _ts(now)
    tags = tags or []
    links = links or []
    if type == "todo":
        meta = {"id": item_id, "title": title, "status": "todo",
                "priority": priority, "assignee": assignee}
        if due:
            meta["due"] = due
        meta["created"] = ts
        meta["updated"] = ts
        meta["tags"] = tags
        meta["links"] = links
        if needs:
            meta["blocked_by"] = needs
        path = store / "todos" / f"{item_id}.md"
    else:
        day = due or ts[:10]
        meta = {"id": item_id, "title": title, "type": type}
        if type == "event":
            meta["date"] = day
        elif type == "decision":
            meta["date"] = ts
        else:  # note
            meta["created"] = ts
        meta["tags"] = tags
        meta["links"] = links
        path = store / TYPE_DIRS[type] / f"{day}-{slugify(title)}.md"
    atomic_write(path, dump_frontmatter(meta, f"{title}\n"))
    return path


def find_item_path(store, item_id):
    items, _ = iter_items(store)
    for it in items:
        if it.get("id") == item_id:
            return it["_path"]
    return None


def is_blocked(store, item):
    blockers = item.get("blocked_by") or []
    if not blockers:
        return False
    by_id = {it.get("id"): it for it in iter_items(store)[0]}
    for b in blockers:
        target = by_id.get(b)
        if target is not None and target.get("status") not in CLOSED:
            return True
    return False


def _load_blocked_by(meta):
    current = meta.get("blocked_by")
    if not isinstance(current, list):
        return [current] if current else []
    return current


def add_blockers(store, item_id, blocker_ids):
    path = find_item_path(store, item_id)
    if path is None:
        raise ValueError(f"not found: {item_id}")
    valid = {it.get("id") for it in iter_items(store)[0]}
    for b in blocker_ids:
        if b == item_id:
            raise ValueError(f"cannot block {item_id} by itself")
        if b not in valid:
            raise ValueError(f"no such item: {b}")
    meta, body = parse_frontmatter(path.read_text())
    current = _load_blocked_by(meta)
    for b in blocker_ids:
        if b not in current:
            current.append(b)
    meta["blocked_by"] = current
    atomic_write(path, dump_frontmatter(meta, body))
    return path


def remove_blockers(store, item_id, blocker_ids=None):
    path = find_item_path(store, item_id)
    if path is None:
        raise ValueError(f"not found: {item_id}")
    meta, body = parse_frontmatter(path.read_text())
    current = _load_blocked_by(meta)
    meta["blocked_by"] = [] if blocker_ids is None else [b for b in current if b not in blocker_ids]
    atomic_write(path, dump_frontmatter(meta, body))
    return path


_PRIORITY_SCORE = {"urgent": 4, "high": 3, "medium": 2, "low": 1}
_FOCUS_STATUSES = {"todo", "in_progress", "in_review"}


def focus_score(item, today=None):
    today = today or date.today()
    score = _PRIORITY_SCORE.get(item.get("priority", "medium"), 2) * 10
    due = _as_date(item.get("due"))
    if due is not None:
        if due < today:
            score += 20
        elif due <= today + timedelta(days=3):
            score += 10
        elif due <= today + timedelta(days=7):
            score += 5
    st = item.get("status")
    score += 8 if st == "in_progress" else 4 if st == "in_review" else 0
    return score


def focus(store, n=3, assignee=None, today=None):
    today = today or date.today()
    todos = list_items(store, type="todo")
    if assignee:
        todos = [it for it in todos if it.get("assignee") == assignee]
    eligible, blocked, backlog = [], [], 0
    for it in todos:
        st = it.get("status")
        if st == "backlog":
            backlog += 1
        elif st in _FOCUS_STATUSES:
            (blocked if is_blocked(store, it) else eligible).append(it)
    eligible.sort(key=lambda i: (-focus_score(i, today), i.get("created", ""), i.get("id", "")))
    return {"items": eligible[:n], "eligible": len(eligible),
            "blocked": blocked, "backlog": backlog}


def set_status(store, item_id, status, now=None):
    if status not in STATUSES:
        raise ValueError(f"unknown status: {status}")
    path = find_item_path(store, item_id)
    if path is None:
        raise ValueError(f"not found: {item_id}")
    meta, body = parse_frontmatter(path.read_text())
    if meta.get("type") in ("decision", "event", "note"):
        raise ValueError(f"{item_id} is a {meta['type']}, not a todo — status does not apply")
    meta["status"] = status
    meta["updated"] = _ts(now)
    atomic_write(path, dump_frontmatter(meta, body))
    return path


def list_items(store, status=None, assignee=None, tag=None, due_before=None, type=None, blocked=None):
    types = [type] if type else None
    items, _ = iter_items(store, types=types)
    out = []
    for it in items:
        if status and it.get("status") != status:
            continue
        if assignee and it.get("assignee") != assignee:
            continue
        if tag and tag not in (it.get("tags") or []):
            continue
        if due_before and not (it.get("due") and it["due"] < due_before):
            continue
        if blocked is not None and is_blocked(store, it) != blocked:
            continue
        out.append(it)
    return out


def search(store, term):
    term = term.lower()
    items, _ = iter_items(store)
    return [it for it in items
            if term in str(it.get("title", "")).lower() or term in it.get("_body", "").lower()]


def _entry_date(it):
    return it.get("date") or it.get("created") or ""


def log(store, since=None):
    items, _ = iter_items(store, types=["decision", "event"])
    if since:
        items = [it for it in items if _entry_date(it)[:10] >= since]
    return sorted(items, key=_entry_date, reverse=True)


def _as_date(s):
    try:
        return date.fromisoformat(str(s)[:10])
    except (ValueError, TypeError):
        return None


def digest(store, today=None):
    today = today or date.today()
    soon_end = today + timedelta(days=3)
    ev_end = today + timedelta(days=14)
    todos = list_items(store, type="todo")
    events = list_items(store, type="event")
    overdue, due_soon, counts = [], [], {}
    for it in todos:
        s = it.get("status", "todo")
        counts[s] = counts.get(s, 0) + 1
        d = _as_date(it.get("due"))
        if d is None or it.get("status") in CLOSED:
            continue
        if d < today:
            overdue.append(it)
        elif today <= d <= soon_end:
            due_soon.append(it)
    upcoming = [it for it in events
                if (_as_date(it.get("date")) and today <= _as_date(it.get("date")) <= ev_end)]
    overdue.sort(key=lambda i: i.get("due", ""))
    due_soon.sort(key=lambda i: i.get("due", ""))
    upcoming.sort(key=lambda i: i.get("date", ""))
    focus_ids = [it["id"] for it in focus(store, n=3, today=today)["items"]]
    return {"overdue": overdue, "due_soon": due_soon, "upcoming_events": upcoming,
            "counts": counts, "today": today.isoformat(), "focus": focus_ids}
import html as _html


def _board_columns(store):
    cols = {s: [] for s in STATUSES}
    cols["uncategorized"] = []
    for it in list_items(store, type="todo"):
        s = it.get("status")
        (cols[s] if s in cols else cols["uncategorized"]).append(it)
    return cols


def _board_order(cols):
    return [s for s in STATUSES if cols[s]] + (["uncategorized"] if cols["uncategorized"] else [])


def render_board(store):
    cols = _board_columns(store)
    order = _board_order(cols)
    if not order:
        return "(no todos)"
    blocked_ids = {it["id"] for it in list_items(store, type="todo") if is_blocked(store, it)}
    lines = ["  ".join(c.upper().ljust(14) for c in order)]
    height = max(len(cols[c]) for c in order)
    for row in range(height):
        cells = []
        for c in order:
            if row < len(cols[c]):
                iid = cols[c][row]["id"]
                cell = ("⛔" + iid) if iid in blocked_ids else iid
            else:
                cell = ""
            cells.append(cell.ljust(14))
        lines.append("  ".join(cells))
    return "\n".join(lines)


def render_board_html(store):
    cols = _board_columns(store)
    order = _board_order(cols)
    parts = ["<!doctype html><html><head><meta charset='utf-8'><title>pm board</title>",
             "<style>body{font-family:sans-serif;background:#111;color:#eee;display:flex;gap:16px;padding:16px}"
             ".col{flex:1}.col h3{border-bottom:1px solid #444}.card{background:#1d1d1d;border:1px solid #333;"
             "border-radius:6px;padding:8px;margin:6px 0}</style></head><body>"]
    for c in order:
        parts.append(f"<div class='col'><h3>{_html.escape(c)}</h3>")
        for it in cols[c]:
            parts.append(f"<div class='card'><b>{it['id']}</b><br>{_html.escape(str(it.get('title','')))}</div>")
        parts.append("</div>")
    parts.append("</body></html>")
    out = "".join(parts)
    views = Path(store) / "views"
    views.mkdir(exist_ok=True)
    atomic_write(views / "board.html", out)
    return out
import json


_HOOK = {
    "hooks": {
        "SessionStart": [
            {"hooks": [{"type": "command",
                        "command": "pm digest 2>/dev/null || true"}]}
        ]
    }
}


def init_store(path):
    path = Path(path)
    for sub in ("todos", "decisions", "events", "notes", "views"):
        (path / sub).mkdir(parents=True, exist_ok=True)
    (path / ".pmroot").write_text("")
    if not (path / "counter.txt").exists():
        (path / "counter.txt").write_text("0\n")
    gi = path / ".gitignore"
    existing = gi.read_text() if gi.exists() else ""
    if "board.html" not in existing:
        gi.write_text(existing + "views/board.html\n__pycache__/\n*.pyc\n")
    claude = path / ".claude"
    claude.mkdir(exist_ok=True)
    (claude / "settings.json").write_text(json.dumps(_HOOK, indent=2) + "\n")
import subprocess


def git_sync(store):
    store = Path(store)
    pull = subprocess.run(["git", "pull", "--no-edit"], cwd=store, capture_output=True, text=True)
    if pull.returncode != 0:
        return False, "git pull failed:\n" + (pull.stderr or pull.stdout)
    if "CONFLICT" in (pull.stdout + pull.stderr):
        return False, "merge conflict — resolve by hand, then re-run pm sync"
    push = subprocess.run(["git", "push"], cwd=store, capture_output=True, text=True)
    if push.returncode != 0:
        return False, "git push failed:\n" + (push.stderr or push.stdout)
    return True, "synced"
import argparse
import shlex
import sys


def _print_focus(store, n=3, assignee=None):
    f = focus(store, n=n, assignee=assignee)
    print(f"🎯 Focus (top {len(f['items'])} of {f['eligible']} actionable)")
    for i, it in enumerate(f["items"], 1):
        bits = [it.get("priority", "")]
        if it.get("status") in ("in_progress", "in_review"):
            bits.append(it["status"])
        if it.get("due"):
            bits.append(f"due {it['due']}")
        meta = " · ".join(b for b in bits if b)
        print(f"{i}. {it['id']:6} [{meta}]  {it.get('title','')}")
    foot = []
    if f["blocked"]:
        refs = ", ".join(it["id"] for it in f["blocked"])
        foot.append(f"⛔ {len(f['blocked'])} blocked ({refs})")
    if f["backlog"]:
        foot.append(f"📦 {f['backlog']} in backlog")
    if foot:
        print("   ".join(foot))


def _print_digest(store):
    d = digest(store)
    print(f"📅 Today: {d['today']}")
    if d.get("focus"):
        print(f"🎯 Focus: {', '.join(d['focus'])}")
    for it in d["overdue"]:
        print(f"⏰ OVERDUE: {it['id']} {it.get('title','')} (due {it.get('due')})")
    for it in d["due_soon"]:
        print(f"🔴 Due soon: {it['id']} {it.get('title','')} (due {it.get('due')})")
    for it in d["upcoming_events"]:
        print(f"🎤 {it.get('title','')} — {it.get('date')}")
    counts = ", ".join(f"{k}:{v}" for k, v in sorted(d["counts"].items()))
    print(f"📊 {counts}" if counts else "📊 no todos yet")


def _build_parser():
    p = argparse.ArgumentParser(prog="pm")
    sub = p.add_subparsers(dest="cmd")
    sp = sub.add_parser("init"); sp.add_argument("path", nargs="?", default=".")
    sp = sub.add_parser("add")
    sp.add_argument("title")
    sp.add_argument("--type", default="todo", choices=list(TYPE_DIRS))
    sp.add_argument("--due"); sp.add_argument("--priority", default="medium", choices=PRIORITIES)
    sp.add_argument("--assignee", default="grd"); sp.add_argument("--tag", action="append")
    sp.add_argument("--link", action="append")
    sp.add_argument("--needs", action="append")
    sp = sub.add_parser("done"); sp.add_argument("id")
    sp = sub.add_parser("status"); sp.add_argument("id"); sp.add_argument("status", choices=STATUSES)
    sp = sub.add_parser("edit"); sp.add_argument("id")
    sp = sub.add_parser("board"); sp.add_argument("--html", action="store_true")
    sub.add_parser("digest")
    sp = sub.add_parser("focus")
    sp.add_argument("--n", type=int, default=3)
    sp.add_argument("--assignee"); sp.add_argument("--mine", action="store_true")
    sp = sub.add_parser("block"); sp.add_argument("id"); sp.add_argument("--by", action="append", required=True)
    sp = sub.add_parser("unblock"); sp.add_argument("id"); sp.add_argument("--by", action="append")
    sp = sub.add_parser("list")
    sp.add_argument("--status", choices=STATUSES); sp.add_argument("--assignee")
    sp.add_argument("--tag"); sp.add_argument("--due-before")
    sp.add_argument("--type", choices=list(TYPE_DIRS))
    sp.add_argument("--blocked", action="store_true")
    sp.add_argument("--unblocked", action="store_true")
    sp = sub.add_parser("show"); sp.add_argument("id")
    sp = sub.add_parser("log"); sp.add_argument("--since")
    sp = sub.add_parser("search"); sp.add_argument("term")
    sub.add_parser("sync")
    return p


def main(argv=None):
    argv = list(sys.argv[1:] if argv is None else argv)
    args = _build_parser().parse_args(argv)
    store = find_store()
    if args.cmd == "init":
        init_store(Path(args.path).resolve()); print("initialized store"); return 0
    if args.cmd == "add":
        print(add_item(store, args.title, type=args.type, due=args.due,
                       priority=args.priority, assignee=args.assignee,
                       tags=args.tag, links=args.link, needs=args.needs)); return 0
    if args.cmd == "done":
        path = find_item_path(store, args.id)
        if path is not None:
            it = load_item(path)
            if is_blocked(store, it):
                print(f"⚠️ {args.id} was still blocked by {', '.join(it.get('blocked_by', []))}")
        set_status(store, args.id, "done"); print(f"{args.id} done"); return 0
    if args.cmd == "status":
        set_status(store, args.id, args.status); print(f"{args.id} → {args.status}"); return 0
    if args.cmd == "edit":
        path = find_item_path(store, args.id)
        if not path:
            print(f"not found: {args.id}"); return 1
        os.system(f'{os.environ.get("EDITOR", "nano")} {shlex.quote(str(path))}'); return 0
    if args.cmd == "board":
        if args.html:
            render_board_html(store); print(str(store / "views" / "board.html"))
        else:
            print(render_board(store))
        return 0
    if args.cmd == "digest":
        _print_digest(store); return 0
    if args.cmd == "focus":
        _print_focus(store, n=args.n, assignee=("grd" if args.mine else args.assignee)); return 0
    if args.cmd == "block":
        add_blockers(store, args.id, args.by); print(f"{args.id} blocked by {', '.join(args.by)}"); return 0
    if args.cmd == "unblock":
        remove_blockers(store, args.id, args.by); print(f"{args.id} unblocked"); return 0
    if args.cmd == "list":
        blocked = True if args.blocked else False if args.unblocked else None
        for it in list_items(store, status=args.status, assignee=args.assignee,
                             tag=args.tag, due_before=args.due_before, type=args.type,
                             blocked=blocked):
            print(f"{it['id']:8} {it.get('status',''):12} {it.get('title','')}")
        return 0
    if args.cmd == "show":
        path = find_item_path(store, args.id)
        if not path:
            print(f"not found: {args.id}"); return 1
        print(path.read_text()); return 0
    if args.cmd == "log":
        for it in log(store, since=args.since):
            print(f"{_entry_date(it):16} {it.get('type',''):9} {it.get('title','')}")
        return 0
    if args.cmd == "search":
        for it in search(store, args.term):
            print(f"{it['id']:8} {it.get('title','')}")
        return 0
    if args.cmd == "sync":
        ok, msg = git_sync(store); print(msg); return 0 if ok else 1
    _build_parser().print_help(); return 0


if __name__ == "__main__":
    sys.exit(main())
