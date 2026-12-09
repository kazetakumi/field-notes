---
name: taxonomy
description: Rules to place knowledge in the RandomLearnings articles. Domain, area, merge or new article. Loaded by the taxonomist and keeper agents.
user-invocable: false
---
# Taxonomy

Levels: **domain**, then **area**, then article. Each piece of knowledge lives in one article only.

## Domains

`DOMAINS` in `scripts/build.py` is the only list. Read it. Do not copy it anywhere.

- Do not add a domain without the user's approval. Propose it, with a reason, and wait.
- You can add an area. Tell the user.
- A domain appears on the site only when it has an article.

Boundaries:

- **AI & ML:** how models work and how they are trained.
- **Agent engineering:** how to build and verify agents and harnesses, and how to work with them.
- **Software engineering:** general practice, languages (Rust and others), testing that does not depend on agents.
- Use the user's own words for a new area where you can.

## Merge or new

1. Search the existing articles first: root attributes, `h2` headings and `dt` terms.
2. If the subject fits an article, merge. Add or change points there.
3. Make a new article only when none fits. It answers one question or explains one concept.
4. Split an article that takes more than 5 minutes to read.
5. Connect subjects with links between articles. Do not copy text.
6. Where the same knowledge is in two articles, keep one and link to it.
