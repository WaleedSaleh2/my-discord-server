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
import sys

import discord
from discord.ext import commands
from dotenv import load_dotenv

import db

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
)

# Under "discord." so bot.run() prints these lines with the library's own log output.
log = logging.getLogger("discord.serverbot")


class ServerBot(commands.Bot):
    def __init__(self, guild_id):
        # Slash commands only, so no Message Content intent is needed.
        super().__init__(
            command_prefix=commands.when_mentioned,
            intents=discord.Intents.default(),
            help_command=None,
            # Nobody is pinged by default, so a game or note named "@everyone"
            # cannot ping the server. /play and /remind allow their own mentions.
            allowed_mentions=discord.AllowedMentions.none(),
        )
        self.guild_id = guild_id
        self.db = None

    async def setup_hook(self):
        self.db = await db.connect()
        for extension in EXTENSIONS:
            await self.load_extension(extension)
        guild = discord.Object(id=self.guild_id)
        self.tree.copy_global_to(guild=guild)
        synced = await self.tree.sync(guild=guild)
        log.info("Synced %d slash commands to the target server", len(synced))

    async def on_ready(self):
        log.info("Logged in as %s", self.user)

    async def close(self):
        await super().close()
        if self.db is not None:
            await self.db.close()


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

    bot = ServerBot(int(guild_id))
    try:
        # Strip spaces and quotes that are easy to paste by mistake.
        bot.run(token.strip().strip("\"'"))
    except discord.LoginFailure:
        sys.exit("Discord rejected the token. Check DISCORD_TOKEN in .env.")


if __name__ == "__main__":
    main()
