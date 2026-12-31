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

## Not in this repository

`.env` (token and server IDs) and `data/` (the database) are ignored by Git.
