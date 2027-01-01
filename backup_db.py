"""Copy data/bot.db to backups/bot-YYYY-MM-DD-HHMM.db.

Safe to run while the bot is running (uses SQLite's online backup).
Keeps the newest 10 copies and deletes older ones.
The backups folder is in .gitignore: the lists are private to the group.
"""

import sqlite3
import sys
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).parent
DB = ROOT / "data" / "bot.db"
BACKUPS = ROOT / "backups"
KEEP = 10


def main() -> int:
    if not DB.exists():
        print(f"No database at {DB}. Nothing to back up.")
        return 1

    BACKUPS.mkdir(exist_ok=True)
    target = BACKUPS / f"bot-{datetime.now():%Y-%m-%d-%H%M}.db"

    source = sqlite3.connect(DB)
    copy = sqlite3.connect(target)
    try:
        source.backup(copy)
    finally:
        copy.close()
        source.close()
    print(f"Saved {target.relative_to(ROOT)} ({target.stat().st_size} bytes)")

    # File names sort by date, so the oldest come first.
    old = sorted(BACKUPS.glob("bot-*.db"))[:-KEEP]
    for path in old:
        path.unlink()
        print(f"Removed old copy {path.name}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
