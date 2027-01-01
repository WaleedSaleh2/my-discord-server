"""/backlog: games we want to try, with votes."""

import discord
from discord import app_commands
from discord.ext import commands


@app_commands.guild_only()
class Backlog(commands.GroupCog, name="backlog", description="Games we want to try"):
    def __init__(self, bot):
        self.bot = bot

    async def _find(self, guild_id, name):
        """Return the stored row for a game name (any letter case), or None."""
        async with self.bot.db.execute(
            "SELECT name, added_by FROM backlog WHERE guild_id = ? AND name = ?",
            (guild_id, name.strip()),
        ) as cur:
            return await cur.fetchone()

    async def _autocomplete(self, interaction, current):
        async with self.bot.db.execute(
            "SELECT name FROM backlog WHERE guild_id = ? ORDER BY name", (interaction.guild_id,)
        ) as cur:
            names = [row["name"] for row in await cur.fetchall()]
        matches = [n for n in names if current.lower() in n.lower()]
        return [app_commands.Choice(name=n, value=n) for n in matches[:25]]

    @app_commands.command(name="add", description="Add a game we want to try")
    @app_commands.describe(game="Game name")
    async def add(self, interaction: discord.Interaction, game: app_commands.Range[str, 1, 80]):
        name = game.strip()
        cur = await self.bot.db.execute(
            "INSERT OR IGNORE INTO backlog (guild_id, name, added_by) VALUES (?, ?, ?)",
            (interaction.guild_id, name, interaction.user.id),
        )
        if not cur.rowcount:
            await interaction.response.send_message(
                f"**{name}** is already in the backlog. Vote for it with `/backlog vote`.",
                ephemeral=True,
            )
            return
        # Adding a game counts as the first vote.
        await self.bot.db.execute(
            "INSERT OR IGNORE INTO backlog_votes (guild_id, name, user_id) VALUES (?, ?, ?)",
            (interaction.guild_id, name, interaction.user.id),
        )
        await self.bot.db.commit()
        await interaction.response.send_message(f"Added **{name}** to the backlog.")

    @app_commands.command(name="vote", description="Vote for a game, or take your vote back")
    @app_commands.describe(game="Game name")
    async def vote(self, interaction: discord.Interaction, game: str):
        row = await self._find(interaction.guild_id, game)
        if row is None:
            await interaction.response.send_message(
                f"**{game.strip()}** is not in the backlog.", ephemeral=True
            )
            return
        db = self.bot.db
        args = (interaction.guild_id, row["name"], interaction.user.id)
        cur = await db.execute(
            "DELETE FROM backlog_votes WHERE guild_id = ? AND name = ? AND user_id = ?", args
        )
        if cur.rowcount:
            message = f"Took back your vote for **{row['name']}**."
        else:
            await db.execute(
                "INSERT INTO backlog_votes (guild_id, name, user_id) VALUES (?, ?, ?)", args
            )
            message = f"You voted for **{row['name']}**."
        await db.commit()
        await interaction.response.send_message(message, ephemeral=True)

    @vote.autocomplete("game")
    async def vote_autocomplete(self, interaction: discord.Interaction, current: str):
        return await self._autocomplete(interaction, current)

    @app_commands.command(name="list", description="Show the backlog, most voted first")
    async def list_games(self, interaction: discord.Interaction):
        async with self.bot.db.execute(
            "SELECT b.name AS name, COUNT(v.user_id) AS votes "
            "FROM backlog b LEFT JOIN backlog_votes v "
            "ON v.guild_id = b.guild_id AND v.name = b.name "
            "WHERE b.guild_id = ? GROUP BY b.name ORDER BY votes DESC, b.name",
            (interaction.guild_id,),
        ) as cur:
            rows = await cur.fetchall()
        if not rows:
            await interaction.response.send_message(
                "The backlog is empty. Add a game with `/backlog add`.", ephemeral=True
            )
            return
        lines = [f"{i}. **{r['name']}**: {r['votes']} vote(s)" for i, r in enumerate(rows, 1)]
        embed = discord.Embed(
            title=f"🕹️ Backlog ({len(rows)})",
            description="\n".join(lines)[:4000],
            colour=discord.Colour.blurple(),
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="remove", description="Remove a game (only who added it, or a moderator)")
    @app_commands.describe(game="Game name")
    async def remove(self, interaction: discord.Interaction, game: str):
        row = await self._find(interaction.guild_id, game)
        if row is None:
            await interaction.response.send_message(
                f"**{game.strip()}** is not in the backlog.", ephemeral=True
            )
            return
        allowed = (
            row["added_by"] == interaction.user.id
            or interaction.user.guild_permissions.manage_messages
        )
        if not allowed:
            await interaction.response.send_message(
                "Only the person who added it, or a moderator, can remove it.", ephemeral=True
            )
            return
        db = self.bot.db
        await db.execute(
            "DELETE FROM backlog_votes WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, row["name"]),
        )
        await db.execute(
            "DELETE FROM backlog WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, row["name"]),
        )
        await db.commit()
        await interaction.response.send_message(f"Removed **{row['name']}** from the backlog.")

    @remove.autocomplete("game")
    async def remove_autocomplete(self, interaction: discord.Interaction, current: str):
        return await self._autocomplete(interaction, current)


async def setup(bot):
    await bot.add_cog(Backlog(bot))
