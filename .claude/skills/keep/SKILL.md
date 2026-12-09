---
name: keep
description: Merge a fetched item into the articles. Plans placement, asks about new domains, writes, rebuilds and checks coverage.
argument-hint: <id> [instructions]
disable-model-invocation: true
---
You are the orchestrator. Do not read the source or the articles yourself.

The input is: $ARGUMENTS
The first word is the item id. The rest are the user's instructions, for example "skip the career advice".

1. Start a `taxonomist` agent. Prompt: the item id and the user's instructions.
2. Show the plan to the user in short form.
3. If the plan has a new domain under **Needs approval**, ask the user with AskUserQuestion. Wait for the answer. A rejected domain means: ask the taxonomist for another placement. For a new area, only tell the user.
4. Start a `keeper` agent. Prompt: the item id, the approved plan, the user's instructions, and the answer about domains.
5. Show the keeper's report word for word. Add nothing.

Run only one `/keep` at a time. Two runs would edit the same articles.
Do not commit or push.
