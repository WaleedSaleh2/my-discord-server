"""/random: pick a game from our saved list and the Steam games we play."""

import random

import discord
from discord import app_commands
from discord.ext import commands

from commands.steam import played_names

PAGE = 30


@app_commands.guild_only()
class RandomGame(commands.GroupCog, name="random", description="Pick a game to play"):
    def __init__(self, bot):
        self.bot = bot

    async def _names(self, guild_id):
        async with self.bot.db.execute(
            "SELECT name FROM games WHERE guild_id = ? ORDER BY name", (guild_id,)
        ) as cur:
            return [row["name"] for row in await cur.fetchall()]

    async def _all_names(self, guild_id):
        """The saved list plus the Steam games we play, without repeats."""
        names = {n.casefold(): n for n in await played_names(self.bot, guild_id)}
        names.update({n.casefold(): n for n in await self._names(guild_id)})
        return [names[key] for key in sorted(names)]

    @app_commands.command(name="add", description="Add a game to the list")
    @app_commands.describe(game="Game name")
    async def add(self, interaction: discord.Interaction, game: app_commands.Range[str, 1, 80]):
        cur = await self.bot.db.execute(
            "INSERT OR IGNORE INTO games (guild_id, name, added_by) VALUES (?, ?, ?)",
            (interaction.guild_id, game.strip(), interaction.user.id),
        )
        # Adding also brings back a Steam game that was removed before.
        await self.bot.db.execute(
            "DELETE FROM steam_hidden WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, game.strip()),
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
        await interaction.response.defer()
        name = game.strip()
        known = {n.casefold() for n in await self._all_names(interaction.guild_id)}
        if name.casefold() not in known:
            await interaction.followup.send(f"**{name}** is not in the list.")
            return
        await self.bot.db.execute(
            "DELETE FROM games WHERE guild_id = ? AND name = ?", (interaction.guild_id, name)
        )
        # Keep it out even if it is also a Steam game.
        await self.bot.db.execute(
            "INSERT OR IGNORE INTO steam_hidden (guild_id, name) VALUES (?, ?)",
            (interaction.guild_id, name),
        )
        await self.bot.db.commit()
        await interaction.followup.send(f"Removed **{name}** from the list.")

    @remove.autocomplete("game")
    async def remove_autocomplete(self, interaction: discord.Interaction, current: str):
        names = await self._all_names(interaction.guild_id)
        matches = [n for n in names if current.lower() in n.lower()]
        return [app_commands.Choice(name=n[:100], value=n[:100]) for n in matches[:25]]

    @app_commands.command(name="list", description="Show the game list")
    @app_commands.describe(page="Page number")
    async def list_games(self, interaction: discord.Interaction, page: app_commands.Range[int, 1, 100] = 1):
        await interaction.response.defer()
        names = await self._all_names(interaction.guild_id)
        if not names:
            await interaction.followup.send(
                "The list is empty. Link Steam with `/steam link`, or use `/random add`."
            )
            return
        pages = (len(names) + PAGE - 1) // PAGE
        page = min(page, pages)
        first = (page - 1) * PAGE
        lines = "\n".join(
            f"{i}. {discord.utils.escape_markdown(n)}"
            for i, n in enumerate(names[first:first + PAGE], first + 1)
        )
        embed = discord.Embed(
            title=f"🎲 Games ({len(names)})", description=lines[:4000], colour=discord.Colour.green()
        )
        embed.set_footer(text=f"Page {page}/{pages}")
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="pick", description="Pick a random game from the list")
    async def pick(self, interaction: discord.Interaction):
        await interaction.response.defer()
        names = await self._all_names(interaction.guild_id)
        if not names:
            await interaction.followup.send(
                "The list is empty. Link Steam with `/steam link`, or use `/random add`."
            )
            return
        await interaction.followup.send(f"🎲 Tonight's pick: **{random.choice(names)}**")


async def setup(bot):
    await bot.add_cog(RandomGame(bot))
