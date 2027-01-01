# my-discord-server

Python tools that build and manage a private Discord server for friends.
The full plan is in [PLAN.md](PLAN.md).

## Setup

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env      # then fill in the values; never commit .env
```

## Build the server layout

Always start with the test server and a dry run:

```powershell
python setup_server.py --dry-run     # prints what would change
python setup_server.py               # applies it to the test server
```

The main server needs `--target main`, and applying changes there also needs `--yes`:

```powershell
python setup_server.py --target main --dry-run
python setup_server.py --target main --yes
```

The script creates what is missing and never deletes anything, so running it
twice is safe. A second run should report "No changes needed."

## Run the bot

```powershell
python bot.py                        # test server
python bot.py --target main --yes    # main server
```

The bot runs on this PC, so its commands stop when the PC is off.
Double-click `start-bot.bat` to run it for the main server (it restarts itself 30 seconds
after a crash; close its window to stop it). A shortcut to it in the Windows Startup folder
(`shell:startup`, named "Respawn HQ bot") starts it at sign-in; delete the shortcut to turn
that off. A second copy refuses to start.
Commands: `/ping`, `/help`, `/play`, `/random`, `/remind`, `/teams`, `/poll`,
`/backlog`, `/tasks`, `/focus`, `/note`, `/project`, `/issue`, `/invite`.
Members can type `/help` in Discord for the guide. See section 7 of [PLAN.md](PLAN.md).

`/invite` makes single-use invites that give roles when a friend joins. It needs the
Server Members intent switched on in the Developer Portal (Bot > Privileged Gateway
Intents), and the ServerBot role needs Manage Roles, Manage Server and Create Invite.

`/project` and `/issue` need a `GITHUB_TOKEN` in `.env`: a fine-grained token limited
to the repositories we use, with Issues set to read and write (see section 8 of PLAN.md).

## Steam

Needs `STEAM_API_KEY` in `.env` (free, https://steamcommunity.com/dev/apikey). Each member
runs `/steam link` once and sets Game details to Public in Steam's privacy settings.
`/library`, `/common` and `/random` use the linked libraries; the bot posts a weekly play
report in `#game-chat` on Fridays from 15:00, or when it next runs.

## Weekly AI news summary

```powershell
python ai_digest.py --dry-run             # print it, post nothing
python ai_digest.py                       # test server
python ai_digest.py --target main --yes   # main server
```

Reads the TechCrunch and Ars Technica AI feeds and asks Claude Code (signed in with
a Claude subscription, so it counts against that plan's usage limit) for the five
main stories in Arabic. Claude gets no tools, and the links come from the feeds.
ServerBot needs View Channel, Send Messages and Embed Links in `#ai-news`.
The Windows task "Respawn HQ weekly AI news" runs `run-digest.bat` every Friday at 15:00
(or at the next start if the PC was off). Output goes to `data/digest.log`.

## Back up the data

```powershell
python backup_db.py
```

Copies `data/bot.db` to `backups/` (newest 10 kept). It is safe while the bot runs.
`backups/` is ignored by Git, because the lists belong to the group.

## Not in this repository

`.env` (token and server IDs) and `data/` (the database) are ignored by Git.
