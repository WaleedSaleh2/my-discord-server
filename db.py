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
    sent INTEGER NOT NULL DEFAULT 0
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
"""


async def connect():
    """Open the database (creating data/ and the tables if needed)."""
    DB_PATH.parent.mkdir(exist_ok=True)
    db = await aiosqlite.connect(DB_PATH)
    db.row_factory = aiosqlite.Row
    await db.executescript(SCHEMA)
    await db.commit()
    return db
