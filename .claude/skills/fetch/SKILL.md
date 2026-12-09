---
name: fetch
description: Fetch a source (a link), check it, log it and show the key points. Does not change articles.
argument-hint: <link> [<link> ...]
disable-model-invocation: true
---
You are the orchestrator. Do not read the source yourself. Its text must not enter this conversation.

For each link in: $ARGUMENTS

1. Start one `fetcher` agent for the link. Give it the link as the whole prompt. For several links, start the agents in parallel, in the foreground.
2. Show each agent's final report to the user word for word. Add nothing. Do not shorten it.
3. If an agent fails, say which link failed and why.

Do not edit articles. Do not commit or push.
