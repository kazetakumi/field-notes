CREATE TABLE IF NOT EXISTS items (
  id             INTEGER PRIMARY KEY,
  captured_at    TEXT NOT NULL DEFAULT (date('now','localtime')),
  title          TEXT NOT NULL,
  source_url     TEXT,
  kind           TEXT NOT NULL DEFAULT 'other'
                 CHECK (kind IN ('article','video','post','repo','paper','other')),
  gist           TEXT NOT NULL,
  verdict        TEXT NOT NULL
                 CHECK (verdict IN ('Solid','Jargon','Slop','Unverified')),
  verdict_reason TEXT NOT NULL,
  look_later     INTEGER NOT NULL DEFAULT 0 CHECK (look_later IN (0,1)),
  later_reason   TEXT,
  status         TEXT NOT NULL DEFAULT 'open'
                 CHECK (status IN ('open','done','dropped')),
  tags           TEXT,  -- comma-separated, lowercase
  raw_text       TEXT,  -- original pasted text
  notes          TEXT
);

-- One idea is stored once. Each source that mentions it adds a row in idea_sources.
CREATE TABLE IF NOT EXISTS ideas (
  id     INTEGER PRIMARY KEY,
  topic  TEXT NOT NULL,  -- key of TOPICS in scripts/log.py
  text   TEXT NOT NULL,
  caveat TEXT            -- error, dispute or limit of the claim
);

CREATE TABLE IF NOT EXISTS idea_sources (
  idea_id    INTEGER NOT NULL REFERENCES ideas(id),
  item_id    INTEGER NOT NULL REFERENCES items(id),
  at_seconds INTEGER,    -- position in a video, if known
  PRIMARY KEY (idea_id, item_id)
);
