"""/project: our projects, each with its GitHub repository."""

import re
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from github_api import REPO_RE, GitHubError


async def project_names(db, guild_id):
    async with db.execute(
        "SELECT name FROM projects WHERE guild_id = ? ORDER BY name", (guild_id,)
    ) as cur:
        return [row["name"] for row in await cur.fetchall()]


async def project_autocomplete(bot, interaction, current):
    names = await project_names(bot.db, interaction.guild_id)
    matches = [n for n in names if current.lower() in n.lower()]
    return [app_commands.Choice(name=n, value=n) for n in matches[:25]]


def clean_repo(text):
    """Accept owner/name or a full GitHub URL; return owner/name."""
    repo = re.sub(r"^https?://github\.com/", "", text.strip()).strip("/")
    return repo.removesuffix(".git")


@app_commands.guild_only()
class Project(commands.GroupCog, name="project", description="Our projects and their GitHub repositories"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="add", description="Register a project and its GitHub repository")
    @app_commands.describe(
        name="Project name",
        repo="GitHub repository, as owner/name or the full link",
        description="Optional short description",
    )
    async def add(
        self,
        interaction: discord.Interaction,
        name: app_commands.Range[str, 1, 50],
        repo: app_commands.Range[str, 3, 120],
        description: Optional[app_commands.Range[str, 1, 200]] = None,
    ):
        repo = clean_repo(repo)
        if not REPO_RE.match(repo):
            await interaction.response.send_message(
                "The repository must look like `owner/name`, for example "
                "`WaleedSaleh2/my-discord-server`.",
                ephemeral=True,
            )
            return
        await interaction.response.defer()
        note = ""
        if self.bot.github.configured:
            try:
                info = await self.bot.github.get_repo(repo)
            except GitHubError as e:
                await interaction.followup.send(f"❌ {e}")
                return
            repo = info["full_name"]
        else:
            note = "\n⚠️ GitHub is not set up, so I did not check that the repository exists."
        cur = await self.bot.db.execute(
            "INSERT OR IGNORE INTO projects (guild_id, name, repo, description, created_by) "
            "VALUES (?, ?, ?, ?, ?)",
            (interaction.guild_id, name.strip(), repo, description, interaction.user.id),
        )
        await self.bot.db.commit()
        if not cur.rowcount:
            await interaction.followup.send(f"❌ A project named **{name.strip()}** already exists.")
            return
        await interaction.followup.send(
            f"✅ Project **{name.strip()}** is linked to <https://github.com/{repo}>.{note}"
        )

    @app_commands.command(name="list", description="Show our projects")
    async def list_projects(self, interaction: discord.Interaction):
        async with self.bot.db.execute(
            "SELECT name, repo, description FROM projects WHERE guild_id = ? ORDER BY name",
            (interaction.guild_id,),
        ) as cur:
            rows = await cur.fetchall()
        if not rows:
            await interaction.response.send_message(
                "No projects yet. Add one with `/project add`.", ephemeral=True
            )
            return
        lines = []
        for row in rows:
            line = f"**{row['name']}**\n[{row['repo']}](https://github.com/{row['repo']})"
            if row["description"]:
                line += f"\n{row['description']}"
            lines.append(line)
        embed = discord.Embed(
            title=f"📁 Projects ({len(rows)})",
            description="\n\n".join(lines)[:4000],
            colour=discord.Colour.blurple(),
        )
        await interaction.response.send_message(embed=embed)

    @app_commands.command(name="remove", description="Remove a project (only who added it, or a moderator)")
    @app_commands.describe(name="Project name")
    async def remove(self, interaction: discord.Interaction, name: str):
        async with self.bot.db.execute(
            "SELECT name, created_by FROM projects WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, name.strip()),
        ) as cur:
            row = await cur.fetchone()
        if row is None:
            await interaction.response.send_message(
                f"I found no project named **{name.strip()}**.", ephemeral=True
            )
            return
        allowed = (
            row["created_by"] == interaction.user.id
            or interaction.user.guild_permissions.manage_messages
        )
        if not allowed:
            await interaction.response.send_message(
                "Only the person who added it, or a moderator, can remove it.", ephemeral=True
            )
            return
        await self.bot.db.execute(
            "DELETE FROM projects WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, row["name"]),
        )
        await self.bot.db.commit()
        await interaction.response.send_message(
            f"Removed project **{row['name']}**. Its GitHub repository is not touched."
        )

    @remove.autocomplete("name")
    async def remove_autocomplete(self, interaction: discord.Interaction, current: str):
        return await project_autocomplete(self.bot, interaction, current)


async def setup(bot):
    await bot.add_cog(Project(bot))
