"""/note: shared notes and links the whole server can search."""

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

PAGE_SIZE = 15
SHOW_CHARS = 300


def format_notes(rows):
    lines = []
    for row in rows:
        text = row["text"]
        if len(text) > SHOW_CHARS:
            text = text[:SHOW_CHARS] + "…"
        tag = f" `{row['tag']}`" if row["tag"] else ""
        lines.append(f"`#{row['id']}`{tag} {text} (<@{row['added_by']}>)")
    return "\n".join(lines)[:4000]


@app_commands.guild_only()
class Note(commands.GroupCog, name="note", description="Shared notes and links"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="add", description="Save a note or a link")
    @app_commands.describe(text="The note or link", tag="Optional label, for example ai or python")
    async def add(
        self,
        interaction: discord.Interaction,
        text: app_commands.Range[str, 1, 1000],
        tag: Optional[app_commands.Range[str, 1, 30]] = None,
    ):
        cur = await self.bot.db.execute(
            "INSERT INTO notes (guild_id, text, tag, added_by) VALUES (?, ?, ?, ?)",
            (interaction.guild_id, text.strip(), tag.strip() if tag else None, interaction.user.id),
        )
        await self.bot.db.commit()
        await interaction.response.send_message(f"Saved note `#{cur.lastrowid}`.", ephemeral=True)

    @app_commands.command(name="list", description="Show the newest notes")
    @app_commands.describe(tag="Only notes with this label")
    async def list_notes(self, interaction: discord.Interaction, tag: str | None = None):
        sql = "SELECT id, text, tag, added_by FROM notes WHERE guild_id = ?"
        params = [interaction.guild_id]
        if tag:
            sql += " AND tag = ?"
            params.append(tag.strip())
        sql += " ORDER BY id DESC LIMIT ?"
        params.append(PAGE_SIZE)
        async with self.bot.db.execute(sql, params) as cur:
            rows = await cur.fetchall()
        await self._send(interaction, rows, "📝 Notes")

    @app_commands.command(name="search", description="Search the notes")
    @app_commands.describe(query="Words to look for")
    async def search(
        self, interaction: discord.Interaction, query: app_commands.Range[str, 1, 100]
    ):
        # Escape LIKE wildcards so the search text is taken literally.
        pattern = "%" + query.strip().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_") + "%"
        async with self.bot.db.execute(
            "SELECT id, text, tag, added_by FROM notes "
            "WHERE guild_id = ? AND (text LIKE ? ESCAPE '\\' OR tag LIKE ? ESCAPE '\\') "
            "ORDER BY id DESC LIMIT ?",
            (interaction.guild_id, pattern, pattern, PAGE_SIZE),
        ) as cur:
            rows = await cur.fetchall()
        await self._send(interaction, rows, f"🔎 Notes matching “{query.strip()}”")

    async def _send(self, interaction, rows, title):
        if not rows:
            await interaction.response.send_message("No notes found.", ephemeral=True)
            return
        embed = discord.Embed(
            title=title, description=format_notes(rows), colour=discord.Colour.blurple()
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="remove", description="Delete a note (only who saved it, or a moderator)")
    @app_commands.describe(note_id="The note number, for example 4")
    async def remove(self, interaction: discord.Interaction, note_id: int):
        async with self.bot.db.execute(
            "SELECT added_by FROM notes WHERE id = ? AND guild_id = ?",
            (note_id, interaction.guild_id),
        ) as cur:
            row = await cur.fetchone()
        if row is None:
            await interaction.response.send_message(
                f"I found no note `#{note_id}`.", ephemeral=True
            )
            return
        allowed = (
            row["added_by"] == interaction.user.id
            or interaction.user.guild_permissions.manage_messages
        )
        if not allowed:
            await interaction.response.send_message(
                "Only the person who saved it, or a moderator, can delete it.", ephemeral=True
            )
            return
        await self.bot.db.execute(
            "DELETE FROM notes WHERE id = ? AND guild_id = ?", (note_id, interaction.guild_id)
        )
        await self.bot.db.commit()
        await interaction.response.send_message(f"Deleted note `#{note_id}`.", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Note(bot))
