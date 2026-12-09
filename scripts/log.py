"""Add or update one item from JSON on stdin, then rebuild later.html and notes/.

No "id" key: insert. With "id": update the given fields. Empty stdin: rebuild only.
"ideas" links ideas to the item:
  {"topic", "text", "caveat"?}                     new idea
  {"idea_id", "topic"?, "text"?, "caveat"?}        existing idea, with optional changes
Each idea can also have "at_seconds".
"""
import html
import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

TOPICS = {
    "training": "Training",
    "architecture-inference": "Architecture and inference",
    "distillation": "Distillation",
    "rl-finetuning": "RL and fine-tuning",
    "strategy": "Strategy",
}

db = sqlite3.connect(ROOT / "db" / "learnings.db")
db.row_factory = sqlite3.Row
db.execute("PRAGMA foreign_keys = ON")
db.executescript((ROOT / "db" / "schema.sql").read_text())


def save_idea(item_id, idea):
    idea_id = idea.pop("idea_id", None)
    at_seconds = idea.pop("at_seconds", None)
    unknown = set(idea) - {"topic", "text", "caveat"}
    if unknown:
        sys.exit(f"Unknown idea fields: {', '.join(sorted(unknown))}")
    if "topic" in idea and idea["topic"] not in TOPICS:
        sys.exit(f"Unknown topic: {idea['topic']}. Use one of: {', '.join(TOPICS)}")
    if idea_id is None:
        names = ", ".join(idea)
        marks = ", ".join("?" * len(idea))
        idea_id = db.execute(f"INSERT INTO ideas ({names}) VALUES ({marks})", list(idea.values())).lastrowid
    elif idea:
        sets = ", ".join(f"{name} = ?" for name in idea)
        db.execute(f"UPDATE ideas SET {sets} WHERE id = ?", [*idea.values(), idea_id])
    db.execute(
        "INSERT OR IGNORE INTO idea_sources (idea_id, item_id, at_seconds) VALUES (?, ?, ?)",
        (idea_id, item_id, at_seconds),
    )


data = sys.stdin.read().strip()
if data:
    item = json.loads(data)
    item_id = item.pop("id", None)
    ideas = item.pop("ideas", [])
    columns = {r["name"] for r in db.execute("PRAGMA table_info(items)")}
    unknown = set(item) - columns
    if unknown:
        sys.exit(f"Unknown fields: {', '.join(sorted(unknown))}")
    with db:
        if item_id is None:
            names = ", ".join(item)
            marks = ", ".join("?" * len(item))
            cur = db.execute(f"INSERT INTO items ({names}) VALUES ({marks})", list(item.values()))
            item_id = cur.lastrowid
        elif item:
            sets = ", ".join(f"{name} = ?" for name in item)
            cur = db.execute(f"UPDATE items SET {sets} WHERE id = ?", [*item.values(), item_id])
            if cur.rowcount == 0:
                sys.exit(f"No item with id {item_id}")
        for idea in ideas:
            save_idea(item_id, idea)
    print(f"Saved item {item_id}")


def esc(value):
    return html.escape(str(value or ""))


def web_url(url):
    return url if (url or "").startswith(("http://", "https://")) else ""


def page(path, title, nav, body):
    path.write_text(f"""<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<style>
body {{ margin:0; background:#fbfaf8; color:#1c1c1e; font:16px/1.6 system-ui,sans-serif;
       display:grid; grid-template-columns:260px minmax(0,70ch); gap:4rem; padding:3rem; }}
nav {{ position:sticky; top:3rem; align-self:start; max-height:calc(100vh - 6rem); overflow:auto; }}
nav a {{ display:block; padding:.25rem 0; font-size:.9rem; }}
nav b {{ display:block; margin-top:1rem; }}
a {{ color:#1f5fbf; text-decoration:none; }}
h1 {{ margin-top:0; }}
article {{ border-top:1px solid #e4e1da; padding:1.5rem 0; }}
article p {{ margin:.25rem 0; }}
h2 {{ margin:0; font-size:1.15rem; }}
.meta {{ color:#6b6b70; font-size:.85rem; }}
.caveat {{ border-left:3px solid #b7791f; padding-left:.75rem; font-size:.95rem; }}
@media (max-width:800px) {{ body {{ display:block; padding:1.5rem; }} nav {{ position:static; }} }}
</style>
<nav>{nav}</nav>
<main><h1>{esc(title)}</h1>{body}</main>
""", encoding="utf-8")


# later.html
rows = db.execute(
    "SELECT * FROM items WHERE look_later = 1 AND status = 'open' ORDER BY id DESC"
).fetchall()


def later_article(r):
    url = web_url(r["source_url"])
    link = f' · <a href="{esc(url)}">source</a>' if url else ""
    return (
        f'<article id="i{r["id"]}"><h2>{esc(r["title"])}</h2>'
        f'<p class="meta">#{r["id"]} · {esc(r["captured_at"])} · {esc(r["verdict"])}{link}</p>'
        f'<p>{esc(r["gist"])}</p>'
        f'<p><b>Why later:</b> {esc(r["later_reason"])}</p></article>'
    )


page(
    ROOT / "later.html",
    "Look later",
    f"<b>Look later ({len(rows)})</b>" + "".join(f'<a href="#i{r["id"]}">{esc(r["title"])}</a>' for r in rows),
    "".join(later_article(r) for r in rows) or "<p>Nothing is open.</p>",
)

# notes/
notes = ROOT / "notes"
notes.mkdir(exist_ok=True)

ideas = db.execute("SELECT * FROM ideas ORDER BY id").fetchall()
links = db.execute(
    "SELECT s.idea_id, s.at_seconds, i.* FROM idea_sources s JOIN items i ON i.id = s.item_id ORDER BY i.id"
).fetchall()
sources = {r["id"]: r for r in links}  # items that have ideas

counts = {t: sum(i["topic"] == t for i in ideas) for t in TOPICS}
topic_links = "".join(f'<a href="{t}.html">{esc(name)} ({counts[t]})</a>' for t, name in TOPICS.items())
source_links = "".join(f'<a href="item-{n}.html">{esc(r["title"])}</a>' for n, r in sorted(sources.items()))
nav = f'<a href="index.html">Index</a><b>Topics</b>{topic_links}<b>Sources</b>{source_links}'


def source_line(link):
    url = web_url(link["source_url"])
    if url and link["at_seconds"] is not None:
        url += f'{"&" if "?" in url else "?"}t={link["at_seconds"]}'
    out = f' · <a href="{esc(url)}">open</a>' if url else ""
    return f'<p class="meta"><a href="item-{link["id"]}.html">{esc(link["title"])}</a>{out}</p>'


def idea_article(idea):
    caveat = f'<p class="caveat">⚠ {esc(idea["caveat"])}</p>' if idea["caveat"] else ""
    cited = "".join(source_line(link) for link in links if link["idea_id"] == idea["id"])
    return f'<article id="n{idea["id"]}"><p>{esc(idea["text"])}</p>{caveat}{cited}</article>'


for topic, name in TOPICS.items():
    body = "".join(idea_article(i) for i in ideas if i["topic"] == topic)
    page(notes / f"{topic}.html", name, nav, body or "<p>No ideas yet.</p>")

for n, r in sources.items():
    url = web_url(r["source_url"])
    link = f' · <a href="{esc(url)}">open</a>' if url else ""
    ids = {x["idea_id"] for x in links if x["id"] == n}
    head = (
        f'<p class="meta">#{n} · {esc(r["captured_at"])} · {esc(r["verdict"])}{link}</p>'
        f'<p>{esc(r["gist"])}</p><p class="meta">{esc(r["verdict_reason"])}</p>'
    )
    page(notes / f"item-{n}.html", r["title"], nav, head + "".join(idea_article(i) for i in ideas if i["id"] in ids))

overview = "".join(
    f'<article><h2><a href="{t}.html">{esc(name)}</a></h2><p class="meta">{counts[t]} ideas</p></article>'
    for t, name in TOPICS.items()
)
page(notes / "index.html", "Notes", nav, overview)
