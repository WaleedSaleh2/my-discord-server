# Discord Server Plan

A private Discord server for 4 friends: gaming, programming and work.
This file is the project reference. Keep it in the root of the GitHub repository and tick tasks as they are finished.

## 1. Decisions

| Topic | Decision | Reason |
|---|---|---|
| Approach | Hybrid | Code builds the server and runs our own commands; ready-made bots deliver updates |
| Servers | One main, one test | Mistakes in code never touch the main server |
| Language | Python with `discord.py` | Clear, and easy for one person to maintain |
| Database | SQLite | One file, no setup, enough for 4 people |
| Code | Private GitHub repository | History and backup; friends can be added later |
| Tools | VS Code with Claude Code | Edits, runs and tests the code on the owner's PC |
| Hosting | Owner's PC | Free. Move to a hosted machine only if 24/7 is needed |
| Roles | Owner, Crew, Gamers, Devs, Bots | No role per game, because the games vary |

**What stops when the PC is off:** only our own bot. Discord hosts the server, and the ready-made bots run on their makers' machines.

## 2. Server layout

| Category | Channel | Type | Purpose |
|---|---|---|---|
| HOME | `general` | Text | Daily chat |
| HOME | `clips` | Text | Clips and highlights |
| HOME | `plans` | Text | When and what we play; `/play` is used here |
| GAMING | `game-chat` | Text | Game talk, settings, builds |
| GAMING | `game-updates` | Text, read-only | Game news and patch notes from MonitoRSS |
| GAMING | `free-games` | Text, read-only | Free game alerts from FreeStuff |
| DEV AND WORK | `dev-chat` | Text | Code questions and tools |
| DEV AND WORK | `projects` | Forum | One post per project |
| DEV AND WORK | `tech-news` | Text, read-only | RSS feeds from MonitoRSS |
| DEV AND WORK | `ai-news` | Text, read-only | AI news from MonitoRSS |
| DEV AND WORK | `github` | Text, read-only | Repository activity by webhook |
| DEV AND WORK | `work` | Text | Opportunities, files, ideas |
| VOICE | `Gaming` | Voice | Playing |
| VOICE | `Chill` | Voice | Talking |
| VOICE | `Focus` | Voice | Working or coding together |
| VOICE | `AFK` | Voice | Idle members are moved here |

If Discord refuses to create the forum channel, enable Community in Server Settings and run the script again.

## 3. Roles and permissions

| Role | Who | Can do |
|---|---|---|
| Owner | Server owner | Everything (comes with ownership, not a role to create) |
| Crew | All 4 friends | See every channel except DEV AND WORK, chat, talk, share screen, add emojis, create events |
| Gamers | Anyone who wants game calls | No extra permissions; exists to be mentioned |
| Devs | The members who work on the projects | See the DEV AND WORK category (Crew alone does not) |
| Bots | Ready-made bots | See and post in their own channels only |

Rules:

- `@everyone` cannot see any channel. Access comes from the Crew role, so a leaked invite exposes nothing.
- Crew cannot send messages in read-only channels.
- Each ready-made bot needs View Channel, Send Messages and Embed Links in its channel.
- No bot gets Administrator.
- Our bot's role must sit above Crew and Gamers in the role list, or it cannot assign them.

## 4. Phases

### Phase 1: Preparation

- [x] Turn on two-factor authentication for the owner's Discord account
- [x] Create the main server and the test server
- [x] Turn on Developer Mode in Discord, then copy both server IDs
- [x] Create an application in the Discord Developer Portal and open its Bot page
- [x] Copy the bot token once and keep it only in `.env`
- [x] Invite the bot to the **test server** with the permissions in section 5
- [x] Install Python, Git and VS Code with Claude Code
- [x] Create a private GitHub repository and clone it

**Done when:** the bot appears (offline) in the test server and the repository opens in VS Code.

### Phase 2: Build script

- [x] Create the project structure in section 6
- [x] Put the layout from section 2 in `config.py`
- [x] Write `setup_server.py` to create roles, categories, channels and permissions
- [x] Make it safe to run twice: create what is missing, never delete anything
- [x] Add a `--dry-run` option that prints changes without making them
- [x] Run on the test server and check the result
- [x] Invite the bot to the main server, dry-run, then run
- [x] Set the AFK channel and timeout by hand in Server Settings

**Done when:** a second run on the main server reports no changes.

### Phase 3: Ready-made bots

- [x] FreeStuff posting to `free-games`
- [x] MonitoRSS posting to `tech-news`; start with 2 or 3 feeds
- [x] MonitoRSS posting to `game-updates`: one general gaming news feed (PC Gamer), because each of us plays a different game (PatchGoblin dropped: too new and small)
- [x] Add `ai-news` to `config.py`, run `setup_server.py` on the test server, then the main server
- [x] MonitoRSS posting to `ai-news`: TechCrunch AI feed, replacing The Verge because the free plan allows only 3 feeds
- [x] GitHub webhook posting to `github` (steps below)
- [x] Mute the update channels so they do not send notifications

Review the permissions on each invite page before accepting, and give each ready-made bot the Bots role (channels are hidden from everyone else). We chose well-known bots only: PatchGoblin was dropped because it is new, run by one developer and in very few servers. Game news comes from RSS feeds in MonitoRSS instead (check a feed URL in the browser before adding it). The free MonitoRSS plan allows 3 feeds in total; we use Ars Technica, PC Gamer and TechCrunch AI (The Verge was replaced). Steam has a news feed per game, but each of us plays a different game and Rocket League has no RSS feed, so per-game updates are a later idea for our own bot.

GitHub webhook:

1. In Discord, open the `github` channel settings, then Integrations, then Webhooks, and create one.
2. Copy its URL and add `/github` to the end.
3. In the GitHub repository, open Settings, then Webhooks, then Add webhook.
4. Paste the URL, set the content type to `application/json`, and save.
5. Push a commit and check that it appears.

**Done when:** each update channel has received a real or test post. The server is usable from here, so friends can be invited now (do Phase 6 first).

### Phase 4: Our own bot

The bot runs on the owner's PC for now (`python bot.py`). Commands stop when the PC is off. Each batch is built, tested on the test server, and only then run on the main server.

Batch 1:

- [x] Bot connects and replies to `/ping`
- [x] `/play`
- [x] `/random`
- [x] `/remind`
- [x] `/teams`
- [x] `/poll`
- [x] Test every Batch 1 command on the test server, then the main one (restart test done on the test server)

Batch 2 (after Batch 1 is tested):

- [x] `/backlog`
- [x] `/tasks`
- [x] `/focus`
- [x] `/note`
- [x] Test every Batch 2 command on the test server, then the main one
- [x] `/help`: a guide to every command for the members. `/help` lists them all, `/help command:play` shows one in full. The text lives in `GUIDE` in `commands/help.py` (add an entry there whenever a command is added; the bot warns in the log if one is missing)

Batch 3 (GitHub projects, needs a `GITHUB_TOKEN` in `.env`):

- [x] Create a fine-grained GitHub token (by hand) and put it in `.env`
- [x] `/project` (register a project and its repository)
- [x] `/issue` (create, list and close issues from Discord)
- [x] Test every Batch 3 command on the test server, then the main one
- [x] Turn on Issues and Pull requests in the GitHub webhook so they appear in `github`

Batch 4 (invites that give roles; needs the Server Members intent and three bot permissions, see section 5):

- [x] `/invite create` and `/invite list`, the roles on joining and the welcome in `general`
- [x] Turn on the Server Members intent and give ServerBot Manage Roles, Manage Server and Create Invite (by hand)
- [ ] Test it on the main server with a real friend joining

Later, based on use: Steam library commands (`/steam link`, `/library`, `/common`; needs a free Steam Web API key in `.env` and each member's Steam game details set to public), `/news` with the latest headlines from our feeds, voice-time stats, a starboard for `clips`.

See section 7 for how each command should behave.

Batch 5 (Steam, needs a `STEAM_API_KEY` in `.env` and each member's Game details set to Public):

- [x] `/steam link`, `unlink`, `week`, `/library`, `/common`; `/random` includes the Steam games we play (one hour or more in total); weekly play report in `game-chat` on Fridays from 15:00
- [x] Test on the test server, then the main one (with the owner's account; friends link after joining)

Family Sharing: the public API lists owned games only, so our family's library is the union of what each of us owns. Borrowed games are counted only through the recently played list (not yet verified with a real borrowed game).

Weekly AI news summary (`ai_digest.py`, uses Claude Code with the owner's Pro subscription, no paid API):

- [x] Write the script and post a summary on the test server
- [x] Owner approves how it looks
- [x] Post it on the main server and schedule it weekly on the PC (Windows task "Respawn HQ weekly AI news", Fridays 15:00, runs `run-digest.bat`)

**Done when:** all commands work on the main server and reminders survive a restart.

### Phase 5: Finishing touches

- [x] Server icon and name (Respawn HQ, icon in `assets/server-icon.png`)
- [ ] Custom emojis, stickers and soundboard sounds
- ~~A repeating event for game night~~ Dropped: we only play together now and then, so `/play` is enough
- [x] A short pinned message in `general` explaining the channels and commands (posted with `/help public:True`)

### Phase 6: Checks and invites

- [x] Use View Server As Role to check what Crew, Devs and `@everyone` can see
- [x] Confirm that Crew and Devs cannot post in read-only channels
- [ ] Make one single-use invite per friend with `/invite create` (Devs for the three who work on projects). The bot gives the roles and welcomes them when they join
- [x] Remove Manage Roles and Manage Channels from the ServerBot role (put them back for a moment before re-running `setup_server.py`)
- [x] Set a reminder to renew the GitHub token before it expires (`/remind when:80d`)
- [ ] Back up `data/bot.db` now and then with `python backup_db.py` (copies go to `backups/`, not to Git)

**Done when:** all 4 members can chat, talk and share their screens.

### Phase 7: Improve

- [ ] After two weeks, remove channels nobody uses
- [ ] Ask the group which command they would really use next
- [ ] Decide whether the bot needs 24/7 hosting (until then `start-bot.bat` runs at Windows sign-in, see README)

Ideas for later: poll for tonight's game, shared game backlog, voice-time stats, project task list, game server status, per-game update tracking in our own bot (no feed limit), Steam sale alerts (FreeStuff covers only 100% off and free weekends; for ordinary discounts try IsThereAnyDeal alerts or a Steam deals RSS feed in MonitoRSS).

## 5. Bot permissions

Install with the scopes `bot` and `applications.commands`.

| Permission | Needed for |
|---|---|
| Manage Channels | Creating categories and channels |
| Manage Roles | Creating roles and setting channel permissions |
| View Channels, Send Messages, Embed Links | Replying and posting |
| Read Message History | Updating its own messages |
| Mention Everyone | Mentioning the Gamers role from `/play` |
| Connect, Speak, Stream | Setting these on voice channels |
| Create Expressions, Create Events | Giving these two to the Crew role |
| Create Invite | `/invite create` makes the single-use invites |
| Manage Server | Reading the invite list, to tell which invite a new member used |
| Manage Roles | Giving Crew, Gamers and Devs to a new member (the bot role must sit above them) |

The bot also needs the **Server Members intent** (Developer Portal > Bot > Privileged Gateway Intents) to see who joins. With fewer than 100 servers this is a switch, with no review.

A bot can only grant permissions that it has itself. If the script gets a "Missing Permissions" error, compare the permission it is setting with this list.

Slash commands do not need the Message Content intent, so leave it off.

After Phase 2, Manage Channels can be removed until the layout changes again. Manage Roles stays, because the bot gives roles to new members. The bot only ever gives Crew, Gamers and Devs (fixed in `commands/invite.py`), never any other role.

## 6. Project structure

```text
discord-server/
├── PLAN.md
├── README.md
├── requirements.txt
├── .env.example        # variable names only, committed
├── .env                # real values, never committed
├── .gitignore
├── config.py           # roles, categories, channels
├── setup_server.py     # builds the server
├── bot.py              # starts the bot
├── db.py               # SQLite tables and connection
├── github_api.py       # small GitHub client used by /project and /issue
├── commands/
│   ├── ping.py
│   ├── help.py
│   ├── play.py
│   ├── random_game.py
│   ├── remind.py
│   ├── teams.py
│   ├── poll.py
│   ├── backlog.py
│   ├── tasks.py
│   ├── focus.py
│   ├── note.py
│   ├── project.py
│   ├── issue.py
│   └── invite.py
└── data/
    └── bot.db          # created on first run, never committed
```

`.env.example`:

```text
DISCORD_TOKEN=
TEST_GUILD_ID=
MAIN_GUILD_ID=
GITHUB_TOKEN=
```

`.gitignore`:

```text
.env
.venv/
__pycache__/
data/
```

`requirements.txt`:

```text
discord.py
python-dotenv
aiosqlite
tzdata
```

## 7. Command behaviour

### `/play game time`

- Mentions Gamers and posts a message with the game and time.
- Buttons: **In**, **Maybe**, **Out**. The message shows who chose what.
- One answer per person; pressing another button changes it.
- Buttons keep working after the bot restarts.

### `/random`

- Picks a game from a list saved in the database.
- `/random add`, `/random remove`, `/random list` and `/random pick`.

### `/remind when text`

- Accepts durations such as `30m`, `2h` or `1d`, or a time such as `21:00`.
- Times are in Asia/Bahrain.
- Mentions the person in the same channel when due.
- Saved in the database. Reminders missed while the bot was off are sent at the next start and marked late.
- Durations can be combined, for example `1h30m`. Times can be `21:00`, `9pm` or `9:30pm`.

### `/teams`

- Splits the people in your voice channel into 2 to 4 random teams.
- Optional `names` (separated by commas) splits those names instead, for people who are not in voice.

### `/poll question options`

- Options are separated by commas, 2 to 5 of them. One button per option.
- One vote per person; pressing another button changes it. Shows counts and percentages.
- Buttons keep working after the bot restarts.

### `/backlog`

- Games we want to try. `/backlog add`, `vote`, `list` and `remove`.
- Adding a game counts as your vote. `vote` again takes the vote back. `list` shows the most voted first.
- Only the person who added a game, or a moderator, can remove it.

### `/tasks`

- A to-do list for each project. `/tasks add project text`, `list`, `done task_id` and `remove task_id`.
- `list` shows open tasks for all projects, or one project; `show_done` also shows finished ones.

### `/focus`

- `/focus start minutes goal` starts a focus timer (default 25 minutes) and pings you in the same channel when it ends.
- `/focus stop` cancels it. One session per person. It survives a restart, like reminders.

### `/note`

- Shared notes and links. `/note add text tag`, `list`, `search` and `remove`.
- Only the person who saved a note, or a moderator, can delete it.

### `/project`

- Our projects, each linked to a GitHub repository. `/project add name repo`, `list` and `remove`.
- `repo` is `owner/name` or the full link. When `GITHUB_TOKEN` is set, the bot checks that the repository exists and the token can reach it.
- Removing a project does not touch the GitHub repository.

### `/issue`

- `/issue create project title body`, `/issue list project` and `/issue close project number`.
- Works on the repository registered for the project. The issue text ends with a line saying who created it from Discord (the issue itself is made by the token owner's GitHub account).
- Pull requests are left out of `list`.

### `/invite` and the welcome

- `/invite create for_whom devs gamers days` (needs Manage Server) makes a single-use invite to `general` that expires after 1 to 7 days (default 2). Crew is always given; Gamers (default yes) and Devs (default no) are optional. The link is shown only to the person who ran the command.
- `/invite list` shows the invites nobody has used yet.
- When a member joins, the bot checks which of its own invites has just disappeared from the server's invite list (a single-use invite is removed once used). If exactly one matches, it gives that member the roles and posts a welcome in `general`.
- If none or several match (two friends joined together, or the invite was not made by `/invite create`), it gives no roles and sends the owner a private message. It never guesses.
- Joins of bots are ignored.

### `/help`

- `/help` shows every command grouped by category, one line each. Only the person who asked sees it.
- `/help command:name` shows one command in full: each sub-command and field, examples and notes.
- `/help public:True` (moderators only) posts the guide in the channel for everyone. Use it in `general`, then pin that message. Plain pasted text mixes Arabic and English badly, so the bot posts it.
- Written in Arabic; syntax and examples stay in English on their own lines.

### Mentions

The bot pings nobody by default, so a game or note named `@everyone` cannot ping the server. `/play` (the Gamers role) and `/remind` (the person) allow their own mentions.

## 8. Security rules

1. The bot token is a password. Never put it in code, GitHub, Discord or an AI chat.
2. If the token leaks, reset it in the Developer Portal immediately. Deleting the commit is not enough.
3. Webhook URLs are secret too: anyone who has one can post in the channel.
4. Check `git status` before the first commit and confirm that `.env` is not listed.
5. Test on the test server first.
6. The `GITHUB_TOKEN` is a password for our repositories. Make it a fine-grained token that can reach only the repositories we use, with only Issues (read and write) and Metadata (read), and give it an expiry. Keep it in `.env` only. If it leaks, delete it on GitHub at once.

## 9. Starting in Claude Code

Open the repository folder in VS Code with this file in it, then send:

```text
Read PLAN.md. We are at Phase 1. Reply in Arabic and keep code and files in English.
Guide me through the steps I must do by hand, one at a time.
Then build Phase 2 for the test server only, starting with --dry-run.
Never ask me for the bot token; I will put it in .env myself.
Tick tasks in PLAN.md as we finish them.
```
