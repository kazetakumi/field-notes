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
