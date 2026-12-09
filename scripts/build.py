"""Build notes/ and later.html from articles/ and the database."""
import html
import re
import sqlite3
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"

DOMAINS = {
    "ai-ml": "AI & ML",
    "agent-engineering": "Agent engineering",
    "software-engineering": "Software engineering",
    "system-design": "System design",
    "web": "Web",
    "ui-ux": "UI/UX",
    "mechanical": "Mechanical",
}

CSS = """
body { margin:0; background:#fbfaf8; color:#1c1c1e; font:17px/1.65 system-ui,sans-serif;
       display:grid; grid-template-columns:260px minmax(0,70ch); gap:4rem; justify-content:center; padding:3rem; }
nav { position:sticky; top:3rem; align-self:start; max-height:calc(100vh - 6rem); overflow:auto; font-size:.85rem; line-height:1.45; }
nav a { display:block; padding:.2rem 0; }
nav a.here { color:#1c1c1e; font-weight:600; }
nav b { display:block; margin:1.25rem 0 .25rem; }
nav .area { color:#6b6b70; text-transform:uppercase; font-size:.72rem; letter-spacing:.06em; margin-top:.6rem; }
a { color:#1f5fbf; text-decoration:none; }
h1 { font-size:2rem; line-height:1.2; margin:.25rem 0 1rem; }
h2 { font-size:1.3rem; margin:2.5rem 0 .5rem; }
li { margin:.4rem 0; }
dt { font-weight:600; margin-top:.6rem; }
dd { margin:0; }
figure { margin:2rem 0; }
svg { width:100%; height:auto; }
sup a { padding:0 .1em; }
.lede { font-size:1.15rem; color:#3a3a3f; }
.meta { color:#6b6b70; font-size:.85rem; }
@media (max-width:850px) { body { display:block; padding:1.5rem; } nav { position:static; } }
"""


def esc(value):
    return html.escape(str(value or ""))


def web_url(url):
    return url if (url or "").startswith(("http://", "https://")) else ""


def plain(fragment):
    text = html.unescape(re.sub(r"<[^>]+>", " ", fragment))
    return " ".join(text.lower().replace("-", " ").split())


def slugify(text):
    return re.sub(r"[^a-z0-9]+", "-", plain(text)).strip("-")


def page(path, title, nav, body):
    path.write_text(
        f'<!doctype html>\n<meta charset="utf-8">\n'
        f'<meta name="viewport" content="width=device-width, initial-scale=1">\n'
        f"<title>{esc(title)}</title>\n<style>{CSS}</style>\n<nav>{nav}</nav>\n<main>{body}</main>\n",
        encoding="utf-8",
    )


def load_articles():
    articles = {}
    for path in sorted((ROOT / "articles").glob("*.html")):
        text = path.read_text(encoding="utf-8")
        root = re.search(r"<article([^>]*)>(.*)</article>", text, re.S)
        attrs = dict(re.findall(r'data-(\w+)="([^"]*)"', root[1]))
        if attrs["domain"] not in DOMAINS:
            raise SystemExit(f"{path.name}: unknown domain {attrs['domain']}")
        title = html.unescape(re.search(r"<h1>(.*?)</h1>", root[2], re.S)[1])
        articles[path.stem] = {**attrs, "title": title, "body": root[2]}
    return articles


def site_nav(articles, here="", sections=()):
    out = ['<a href="index.html">Home</a><a href="glossary.html">Glossary</a><a href="../later.html">Look later</a>']
    for domain, name in DOMAINS.items():
        mine = {s: a for s, a in articles.items() if a["domain"] == domain}
        if not mine:
            continue
        out.append(f"<b>{esc(name)}</b>")
        for area in sorted({a["area"] for a in mine.values()}):
            out.append(f'<div class="area">{area}</div>')
            for slug, a in mine.items():
                if a["area"] == area:
                    cls = ' class="here"' if slug == here else ""
                    out.append(f'<a href="{slug}.html"{cls}>{esc(a["title"])}</a>')
    if sections:
        out.append("<b>On this page</b>")
        out.extend(f'<a href="#{i}">{t}</a>' for i, t in sections)
    return "".join(out)


def build_article(slug, a, articles, items):
    cited = []  # item ids in order of first citation

    def cite(match):
        item = int(match[1])
        if item not in items:
            raise SystemExit(f"{slug}: cites unknown item {item}")
        if item not in cited:
            cited.append(item)
        n = cited.index(item) + 1
        return f'<sup><a href="#sources">{n}</a></sup>'

    body = re.sub(r'<cite data-item="(\d+)"></cite>', cite, a["body"])
    sections = []

    def anchor(match):
        sections.append((slugify(match[1]), match[1]))
        return f'<h2 id="{slugify(match[1])}">{match[1]}</h2>'

    body = re.sub(r"<h2>(.*?)</h2>", anchor, body)

    back = [(s, o) for s, o in articles.items() if s != slug and f'href="{slug}.html' in o["body"]]
    if back:
        body += '<h2 id="linked">Linked from</h2><ul>' + "".join(
            f'<li><a href="{s}.html">{esc(o["title"])}</a></li>' for s, o in back
        ) + "</ul>"
    body += '<h2 id="sources">Sources</h2><ol>' + "".join(
        f'<li><a href="source-{i}.html">{esc(items[i]["title"])}</a> <span class="meta">· {esc(items[i]["verdict"])}</span></li>'
        for i in cited
    ) + "</ol>"
    sections.append(("sources", "Sources"))

    minutes = max(1, round(len(plain(a["body"]).split()) / 200))
    crumb = f'<p class="meta">{esc(DOMAINS[a["domain"]])} › {a["area"]} · {minutes} min read</p>'
    page(NOTES / f"{slug}.html", a["title"], site_nav(articles, slug, sections), crumb + body)
    return cited


def build_notes(db):
    articles = load_articles()
    items = {r["id"]: r for r in db.execute("SELECT * FROM items")}
    NOTES.mkdir(exist_ok=True)
    for old in NOTES.glob("*.html"):
        old.unlink()

    used = {}  # item id -> slugs that cite it
    for slug, a in articles.items():
        for item in build_article(slug, a, articles, items):
            used.setdefault(item, []).append(slug)

    nav = site_nav(articles)

    home = "<h1>Notes</h1>"
    for domain, name in DOMAINS.items():
        mine = [(s, a) for s, a in articles.items() if a["domain"] == domain]
        if mine:
            home += f"<h2>{esc(name)}</h2><ul>" + "".join(
                f'<li><a href="{s}.html">{esc(a["title"])}</a><div class="meta">{a["summary"]}</div></li>'
                for s, a in mine
            ) + "</ul>"
    page(NOTES / "index.html", "Notes", nav, home)

    terms = sorted(
        (
            (term, meaning, slug)
            for slug, a in articles.items()
            for term, meaning in re.findall(r"<dt>(.*?)</dt>\s*<dd>(.*?)</dd>", a["body"], re.S)
        ),
        key=lambda t: plain(t[0]),
    )
    glossary = "<h1>Glossary</h1><dl>" + "".join(
        f'<dt>{t}</dt><dd>{m} <a class="meta" href="{s}.html">{esc(articles[s]["title"])}</a></dd>' for t, m, s in terms
    ) + "</dl>"
    page(NOTES / "glossary.html", "Glossary", nav, glossary)

    everything = plain(" ".join(a["body"] for a in articles.values()))
    for item_id, slugs in used.items():
        r = items[item_id]
        blocks = dict(re.findall(r"^(TERMS|IDEAS)\n(.*?)(?=\n\n|\Z)", r["notes"] or "", re.M | re.S))
        url = web_url(r["source_url"])
        link = f' · <a href="{esc(url)}">open</a>' if url else ""
        body = (
            f'<h1>{esc(r["title"])}</h1><p class="meta">#{item_id} · {esc(r["captured_at"])} · {esc(r["verdict"])}{link}</p>'
            f'<p>{esc(r["gist"])}</p><p>{esc(r["verdict_reason"])}</p><h2>In these articles</h2><ul>'
            + "".join(f'<li><a href="{s}.html">{esc(articles[s]["title"])}</a></li>' for s in slugs)
            + "</ul><h2>Raw ideas</h2><ul>"
            + "".join(f"<li>{esc(i)}</li>" for i in blocks.get("IDEAS", "").splitlines())
            + "</ul>"
        )
        page(NOTES / f"source-{item_id}.html", r["title"], nav, body)

        missing = [t for t in blocks.get("TERMS", "").splitlines() if plain(t) not in everything]
        if missing:
            print(f"Item {item_id}: terms in no article: {', '.join(missing)}")
    print(f"Built {len(articles)} articles, {len(terms)} glossary terms")


def build_later(db):
    rows = db.execute("SELECT * FROM items WHERE look_later = 1 AND status = 'open' ORDER BY id DESC").fetchall()
    nav = f'<a href="notes/index.html">Notes</a><b>Look later ({len(rows)})</b>' + "".join(
        f'<a href="#i{r["id"]}">{esc(r["title"])}</a>' for r in rows
    )
    body = "<h1>Look later</h1>"
    for r in rows:
        url = web_url(r["source_url"])
        link = f' · <a href="{esc(url)}">source</a>' if url else ""
        body += (
            f'<h2 id="i{r["id"]}">{esc(r["title"])}</h2>'
            f'<p class="meta">#{r["id"]} · {esc(r["captured_at"])} · {esc(r["verdict"])}{link}</p>'
            f'<p>{esc(r["gist"])}</p><p><b>Why later:</b> {esc(r["later_reason"])}</p>'
        )
    page(ROOT / "later.html", "Look later", nav, body if rows else body + "<p>Nothing is open.</p>")


database = sqlite3.connect(ROOT / "db" / "learnings.db")
database.row_factory = sqlite3.Row
build_notes(database)
build_later(database)
