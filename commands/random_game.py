"""/random: pick a game from a list saved in the database."""

import random

import discord
from discord import app_commands
from discord.ext import commands


@app_commands.guild_only()
class RandomGame(commands.GroupCog, name="random", description="Pick a game to play"):
    def __init__(self, bot):
        self.bot = bot

    async def _names(self, guild_id):
        async with self.bot.db.execute(
            "SELECT name FROM games WHERE guild_id = ? ORDER BY name", (guild_id,)
        ) as cur:
            return [row["name"] for row in await cur.fetchall()]

    @app_commands.command(name="add", description="Add a game to the list")
    @app_commands.describe(game="Game name")
    async def add(self, interaction: discord.Interaction, game: app_commands.Range[str, 1, 80]):
        cur = await self.bot.db.execute(
            "INSERT OR IGNORE INTO games (guild_id, name, added_by) VALUES (?, ?, ?)",
            (interaction.guild_id, game.strip(), interaction.user.id),
        )
        await self.bot.db.commit()
        if cur.rowcount:
            await interaction.response.send_message(f"Added **{game.strip()}** to the list.")
        else:
            await interaction.response.send_message(
                f"**{game.strip()}** is already in the list.", ephemeral=True
            )

    @app_commands.command(name="remove", description="Remove a game from the list")
    @app_commands.describe(game="Game name")
    async def remove(self, interaction: discord.Interaction, game: str):
        cur = await self.bot.db.execute(
            "DELETE FROM games WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, game.strip()),
        )
        await self.bot.db.commit()
        if cur.rowcount:
            await interaction.response.send_message(f"Removed **{game.strip()}** from the list.")
        else:
            await interaction.response.send_message(
                f"**{game.strip()}** is not in the list.", ephemeral=True
            )

    @remove.autocomplete("game")
    async def remove_autocomplete(self, interaction: discord.Interaction, current: str):
        names = await self._names(interaction.guild_id)
        matches = [n for n in names if current.lower() in n.lower()]
        return [app_commands.Choice(name=n, value=n) for n in matches[:25]]

    @app_commands.command(name="list", description="Show the game list")
    async def list_games(self, interaction: discord.Interaction):
        names = await self._names(interaction.guild_id)
        if not names:
            await interaction.response.send_message(
                "The list is empty. Add a game with `/random add`.", ephemeral=True
            )
            return
        lines = "\n".join(f"{i}. {n}" for i, n in enumerate(names, 1))
        await interaction.response.send_message(f"**Games ({len(names)})**\n{lines}")

    @app_commands.command(name="pick", description="Pick a random game from the list")
    async def pick(self, interaction: discord.Interaction):
        names = await self._names(interaction.guild_id)
        if not names:
            await interaction.response.send_message(
                "The list is empty. Add a game with `/random add`.", ephemeral=True
            )
            return
        await interaction.response.send_message(f"🎲 Tonight's pick: **{random.choice(names)}**")


async def setup(bot):
    await bot.add_cog(RandomGame(bot))
