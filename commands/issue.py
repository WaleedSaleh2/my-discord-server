"""/issue: create, list and close GitHub issues for our projects."""

from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands

from commands.project import project_autocomplete
from github_api import GitHubError


@app_commands.guild_only()
class Issue(commands.GroupCog, name="issue", description="GitHub issues for our projects"):
    def __init__(self, bot):
        self.bot = bot

    async def _project(self, interaction, name):
        """Return the project row, or tell the user what is wrong and return None."""
        async with self.bot.db.execute(
            "SELECT name, repo FROM projects WHERE guild_id = ? AND name = ?",
            (interaction.guild_id, name.strip()),
        ) as cur:
            row = await cur.fetchone()
        if row is None:
            await interaction.response.send_message(
                f"I found no project named **{name.strip()}**. Add it with `/project add`.",
                ephemeral=True,
            )
            return None
        if not self.bot.github.configured:
            await interaction.response.send_message(
                "GitHub is not set up yet (the owner must add GITHUB_TOKEN).", ephemeral=True
            )
            return None
        return row

    @app_commands.command(name="create", description="Create an issue on the project's GitHub repository")
    @app_commands.describe(project="Project name", title="Short title", body="Optional details")
    async def create(
        self,
        interaction: discord.Interaction,
        project: str,
        title: app_commands.Range[str, 1, 200],
        body: Optional[app_commands.Range[str, 1, 2000]] = None,
    ):
        row = await self._project(interaction, project)
        if row is None:
            return
        await interaction.response.defer()
        text = (body.strip() + "\n\n" if body else "") + (
            f"---\n*Created from Discord by {interaction.user.display_name}*"
        )
        try:
            issue = await self.bot.github.create_issue(row["repo"], title.strip(), text)
        except GitHubError as e:
            await interaction.followup.send(f"❌ {e}")
            return
        await interaction.followup.send(
            f"🐛 Issue **#{issue['number']}** created in **{row['name']}**: {title.strip()}\n"
            f"{issue['html_url']}"
        )

    @app_commands.command(name="list", description="Show the open issues of a project")
    @app_commands.describe(project="Project name")
    async def list_issues(self, interaction: discord.Interaction, project: str):
        row = await self._project(interaction, project)
        if row is None:
            return
        await interaction.response.defer()
        try:
            issues = await self.bot.github.list_issues(row["repo"])
        except GitHubError as e:
            await interaction.followup.send(f"❌ {e}")
            return
        if not issues:
            await interaction.followup.send(f"No open issues in **{row['name']}** 🎉")
            return
        lines = [f"[#{i['number']}]({i['html_url']}) {i['title']}" for i in issues]
        embed = discord.Embed(
            title=f"🐛 Open issues: {row['name']}",
            description="\n".join(lines)[:4000],
            colour=discord.Colour.blurple(),
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="close", description="Close an issue")
    @app_commands.describe(project="Project name", number="The issue number, for example 3")
    async def close(self, interaction: discord.Interaction, project: str, number: int):
        row = await self._project(interaction, project)
        if row is None:
            return
        await interaction.response.defer()
        try:
            await self.bot.github.close_issue(row["repo"], number)
        except GitHubError as e:
            await interaction.followup.send(f"❌ {e}")
            return
        await interaction.followup.send(f"✅ Closed issue **#{number}** in **{row['name']}**.")

    @create.autocomplete("project")
    async def create_autocomplete(self, interaction: discord.Interaction, current: str):
        return await project_autocomplete(self.bot, interaction, current)

    @list_issues.autocomplete("project")
    async def list_autocomplete(self, interaction: discord.Interaction, current: str):
        return await project_autocomplete(self.bot, interaction, current)

    @close.autocomplete("project")
    async def close_autocomplete(self, interaction: discord.Interaction, current: str):
        return await project_autocomplete(self.bot, interaction, current)


async def setup(bot):
    await bot.add_cog(Issue(bot))
