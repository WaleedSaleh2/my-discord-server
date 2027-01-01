"""Starts the bot.

Usage:
    python bot.py                     run on the test server
    python bot.py --target main --yes run on the main server

Slash commands are synced to one server only (the chosen target), so they
appear there at once. Stop the bot with Ctrl+C.
"""

import argparse
import logging
import os
import socket
import sys

import discord
from discord.ext import commands
from dotenv import load_dotenv

import db
from commands.help import missing_from_guide
from github_api import GitHub
from steam_api import Steam

# Command modules in the commands/ folder (loaded by name).
EXTENSIONS = (
    "commands.ping",
    "commands.help",
    "commands.play",
    "commands.random_game",
    "commands.remind",
    "commands.teams",
    "commands.poll",
    "commands.backlog",
    "commands.tasks",
    "commands.focus",
    "commands.note",
    "commands.project",
    "commands.issue",
    "commands.invite",
    "commands.steam",
)

# Under "discord." so bot.run() prints these lines with the library's own log output.
log = logging.getLogger("discord.serverbot")


class ServerBot(commands.Bot):
    def __init__(self, guild_id, github_token=None, steam_key=None):
        # Slash commands only, so no Message Content intent is needed. The Server
        # Members intent (switched on in the developer portal) lets the bot see
        # who joins, to give roles from /invite create invites.
        intents = discord.Intents.default()
        intents.members = True
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=intents,
            help_command=None,
            # Nobody is pinged by default, so a game or note named "@everyone"
            # cannot ping the server. /play and /remind allow their own mentions.
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.guild_id = guild_id
        self.db = None
        self.github = GitHub(github_token)
        self.steam = Steam(steam_key)

    async def setup_hook(self):
        self.db = await db.connect()
        await self.github.start()
        await self.steam.start()
        if not self.steam.configured:
            log.warning("STEAM_API_KEY is empty: the Steam commands will not work")
        if not self.github.configured:
            log.warning("GITHUB_TOKEN is empty: /issue will not work and /project will not check repositories")
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        # Keep the /help guide in step with the commands.
        no_entry, no_command = missing_from_guide(c.name for c in self.tree.get_commands())
        if no_entry:
            log.warning("These commands have no entry in the /help guide: %s", ", ".join(no_entry))
        if no_command:
            log.warning("The /help guide mentions commands that do not exist: %s", ", ".join(no_command))
        guild = discord.Object(id=self.guild_id)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        log.info("Synced %d slash commands to the target server", len(synced))

    async def on_ready(self):
        log.info("Logged in as %s", self.user)

    async def close(self):
        await super().close()
        await self.github.close()
        await self.steam.close()
        if self.db is not None:
            await self.db.close()


LOCK_PORTS = {"test": 47611, "main": 47612}


def lock_single_instance(target):
    """Stop a second copy from starting for the same server.

    Two copies would both answer every command and both welcome a new member.
    The lock is a local port that only one program can hold; it is released
    automatically when the bot stops or crashes. Keep the returned socket alive.
    """
    lock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    try:
        lock.bind(("127.0.0.1", LOCK_PORTS[target]))
    except OSError:
        sys.exit(f"The bot is already running for the {target} server. "
                 "Close the other window first.")
    return lock


def main():
    parser = argparse.ArgumentParser(description="Run the Discord bot.")
    parser.add_argument("--target", choices=("test", "main"), default="test",
                        help="which server gets the slash commands (default: test)")
    parser.add_argument("--yes", action="store_true",
                        help="required to run on the main server")
    args = parser.parse_args()

    if args.target == "main" and not args.yes:
        sys.exit("Refusing to run on the main server without --yes. "
                 "Test everything on the test server first.")

    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")
    guild_var = "TEST_GUILD_ID" if args.target == "test" else "MAIN_GUILD_ID"
    guild_id = os.getenv(guild_var)
    if not token:
        sys.exit("DISCORD_TOKEN is empty. Put it in .env.")
    if not guild_id or not guild_id.strip().isdigit():
        sys.exit(f"{guild_var} is empty or not a number. Put it in .env.")

    lock = lock_single_instance(args.target)  # noqa: F841 (must stay referenced)
    bot = ServerBot(int(guild_id), os.getenv("GITHUB_TOKEN"), os.getenv("STEAM_API_KEY"))
    try:
        # Strip spaces and quotes that are easy to paste by mistake.
        bot.run(token.strip().strip("\"'"))
    except discord.LoginFailure:
        sys.exit("Discord rejected the token. Check DISCORD_TOKEN in .env.")
    except discord.PrivilegedIntentsRequired:
        sys.exit("Turn on SERVER MEMBERS INTENT: Developer Portal > your app > Bot > "
                 "Privileged Gateway Intents. Then run the bot again.")


if __name__ == "__main__":
    main()
