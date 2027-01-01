"""/teams: split people into random teams."""

import random
import re
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

MAX_PLAYERS = 30


class Teams(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="teams", description="Split people into random teams")
    @app_commands.describe(
        teams="How many teams (2 to 4)",
        names="Optional names separated by commas. Default: people in your voice channel",
    )
    @app_commands.guild_only()
    async def teams(
        self,
        interaction: discord.Interaction,
        teams: app_commands.Range[int, 2, 4] = 2,
        names: Optional[str] = None,
    ):
        if names:
            players = [n.strip() for n in re.split(r"[,\n]", names) if n.strip()]
        else:
            voice = interaction.user.voice
            if voice is None or voice.channel is None:
                await interaction.response.send_message(
                    "Join a voice channel first, or pass `names` separated by commas.",
                    ephemeral=True,
                )
                return
            players = [m.mention for m in voice.channel.members if not m.bot]

        if len(players) < teams:
            await interaction.response.send_message(
                f"I need at least {teams} people for {teams} teams (found {len(players)}).",
                ephemeral=True,
            )
            return
        if len(players) > MAX_PLAYERS:
            await interaction.response.send_message(
                f"Too many people (max {MAX_PLAYERS}).", ephemeral=True
            )
            return

        random.shuffle(players)
        embed = discord.Embed(title="🎲 Random teams", colour=discord.Colour.blurple())
        for i in range(teams):
            members = players[i::teams]
            embed.add_field(
                name=f"Team {i + 1} ({len(members)})",
                value="\n".join(members),
                inline=True,
            )
        await interaction.response.send_message(embed=embed)


async def setup(bot):
    await bot.add_cog(Teams(bot))
