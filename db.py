"""SQLite connection and tables. The database file is data/bot.db (never committed)."""

from pathlib import Path

import aiosqlite

DB_PATH = Path(__file__).parent / "data" / "bot.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS games (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    added_by INTEGER NOT NULL,
    PRIMARY KEY (guild_id, name)
);

CREATE TABLE IF NOT EXISTS reminders (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id INTEGER NOT NULL,
    guild_id INTEGER,
    channel_id INTEGER NOT NULL,
    due_at INTEGER NOT NULL,          -- unix seconds (UTC)
    text TEXT NOT NULL,
    sent INTEGER NOT NULL DEFAULT 0,
    kind TEXT NOT NULL DEFAULT 'remind'   -- remind, or focus for /focus sessions
);
CREATE INDEX IF NOT EXISTS idx_reminders_due ON reminders (sent, due_at);

CREATE TABLE IF NOT EXISTS plans (
    message_id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL,
    creator_id INTEGER NOT NULL,
    game TEXT NOT NULL,
    when_text TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS plan_votes (
    message_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    choice TEXT NOT NULL,             -- in, maybe or out
    PRIMARY KEY (message_id, user_id)
);

CREATE TABLE IF NOT EXISTS polls (
    message_id INTEGER PRIMARY KEY,
    guild_id INTEGER NOT NULL,
    channel_id INTEGER NOT NULL,
    creator_id INTEGER NOT NULL,
    question TEXT NOT NULL,
    options TEXT NOT NULL             -- JSON list of option labels
);
CREATE TABLE IF NOT EXISTS poll_votes (
    message_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    option_idx INTEGER NOT NULL,
    PRIMARY KEY (message_id, user_id)
);

CREATE TABLE IF NOT EXISTS backlog (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    added_by INTEGER NOT NULL,
    PRIMARY KEY (guild_id, name)
);
CREATE TABLE IF NOT EXISTS backlog_votes (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    user_id INTEGER NOT NULL,
    PRIMARY KEY (guild_id, name, user_id)
);

CREATE TABLE IF NOT EXISTS tasks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    project TEXT NOT NULL COLLATE NOCASE,
    text TEXT NOT NULL,
    created_by INTEGER NOT NULL,
    done INTEGER NOT NULL DEFAULT 0,
    done_by INTEGER
);

CREATE TABLE IF NOT EXISTS projects (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    repo TEXT NOT NULL,               -- owner/name on GitHub
    description TEXT,
    created_by INTEGER NOT NULL,
    PRIMARY KEY (guild_id, name)
);

-- One-use invites made by /invite create and the roles each stands for.
CREATE TABLE IF NOT EXISTS invite_roles (
    code TEXT PRIMARY KEY,
    guild_id INTEGER NOT NULL,
    label TEXT NOT NULL,              -- who it is for, only for the owner's memory
    devs INTEGER NOT NULL,            -- 1 = also give Devs
    gamers INTEGER NOT NULL,          -- 1 = also give Gamers
    created_by INTEGER NOT NULL,
    expires_at INTEGER NOT NULL,      -- unix seconds (UTC)
    claimed_by INTEGER                -- the member who joined with it
);

CREATE TABLE IF NOT EXISTS notes (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    guild_id INTEGER NOT NULL,
    text TEXT NOT NULL,
    tag TEXT COLLATE NOCASE,
    added_by INTEGER NOT NULL
);

-- /steam: linked profiles, playtime totals at the last weekly report, the
-- games taken out of /random, and when the report was last posted.
CREATE TABLE IF NOT EXISTS steam_links (
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    steam_id TEXT NOT NULL,
    persona TEXT NOT NULL,
    linked_at INTEGER NOT NULL,
    baseline_at INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id)
);
CREATE TABLE IF NOT EXISTS steam_baseline (
    guild_id INTEGER NOT NULL,
    user_id INTEGER NOT NULL,
    appid INTEGER NOT NULL,
    minutes INTEGER NOT NULL,
    PRIMARY KEY (guild_id, user_id, appid)
);
CREATE TABLE IF NOT EXISTS steam_hidden (
    guild_id INTEGER NOT NULL,
    name TEXT NOT NULL COLLATE NOCASE,
    PRIMARY KEY (guild_id, name)
);
CREATE TABLE IF NOT EXISTS steam_reports (
    guild_id INTEGER PRIMARY KEY,
    posted_at INTEGER NOT NULL
);
"""


async def _migrate(db):
    """Bring a database made by an older version up to date."""
    async with db.execute("PRAGMA table_info(reminders)") as cur:
        columns = {row["name"] for row in await cur.fetchall()}
    if "kind" not in columns:
        await db.execute(
            "ALTER TABLE reminders ADD COLUMN kind TEXT NOT NULL DEFAULT 'remind'"
        )


async def connect():
    """Open the database (creating data/ and the tables if needed)."""
    DB_PATH.parent.mkdir(exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.executescript(SCHEMA)
    await _migrate(db)
    await db.commit()
    return db
