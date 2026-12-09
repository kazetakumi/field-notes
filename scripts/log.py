"""Add or update one item from JSON on stdin, then rebuild the pages.

No "id" key: insert. With "id": update the given fields. Empty stdin: rebuild only.
"""
import json
import runpy
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

db = sqlite3.connect(ROOT / "db" / "learnings.db")
db.executescript((ROOT / "db" / "schema.sql").read_text())

data = sys.stdin.read().strip()
if data:
    item = json.loads(data)
    item_id = item.pop("id", None)
    columns = {r[1] for r in db.execute("PRAGMA table_info(items)")}
    unknown = set(item) - columns
    if unknown:
        sys.exit(f"Unknown fields: {', '.join(sorted(unknown))}")
    with db:
        if item_id is None:
            names = ", ".join(item)
            marks = ", ".join("?" * len(item))
            cur = db.execute(f"INSERT INTO items ({names}) VALUES ({marks})", list(item.values()))
            item_id = cur.lastrowid
        else:
            sets = ", ".join(f"{name} = ?" for name in item)
            cur = db.execute(f"UPDATE items SET {sets} WHERE id = ?", [*item.values(), item_id])
            if cur.rowcount == 0:
                sys.exit(f"No item with id {item_id}")
    print(f"Saved item {item_id}")

runpy.run_path(str(ROOT / "scripts" / "build.py"))
