"""/tasks: a to-do list for each project."""

import discord
from discord import app_commands
from discord.ext import commands


@app_commands.guild_only()
class Tasks(commands.GroupCog, name="tasks", description="Project task lists"):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="add", description="Add a task to a project")
    @app_commands.describe(project="Project name", text="What needs doing")
    async def add(
        self,
        interaction: discord.Interaction,
        project: app_commands.Range[str, 1, 50],
        text: app_commands.Range[str, 1, 300],
    ):
        cur = await self.bot.db.execute(
            "INSERT INTO tasks (guild_id, project, text, created_by) VALUES (?, ?, ?, ?)",
            (interaction.guild_id, project.strip(), text.strip(), interaction.user.id),
        )
        await self.bot.db.commit()
        await interaction.response.send_message(
            f"Added task `#{cur.lastrowid}` to **{project.strip()}**: {text.strip()}"
        )

    @add.autocomplete("project")
    async def project_autocomplete(self, interaction: discord.Interaction, current: str):
        # Projects that already have tasks, plus the ones registered with /project.
        async with self.bot.db.execute(
            "SELECT project AS name FROM tasks WHERE guild_id = ? "
            "UNION SELECT name FROM projects WHERE guild_id = ? ORDER BY name",
            (interaction.guild_id, interaction.guild_id),
        ) as cur:
            names = [row["name"] for row in await cur.fetchall()]
        matches = [n for n in names if current.lower() in n.lower()]
        return [app_commands.Choice(name=n, value=n) for n in matches[:25]]

    @app_commands.command(name="list", description="Show open tasks")
    @app_commands.describe(
        project="Only this project (default: all projects)",
        show_done="Also show finished tasks",
    )
    async def list_tasks(
        self,
        interaction: discord.Interaction,
        project: str | None = None,
        show_done: bool = False,
    ):
        sql = "SELECT id, project, text, done FROM tasks WHERE guild_id = ?"
        params = [interaction.guild_id]
        if project:
            sql += " AND project = ?"
            params.append(project.strip())
        if not show_done:
            sql += " AND done = 0"
        sql += " ORDER BY project, id"
        async with self.bot.db.execute(sql, params) as cur:
            rows = await cur.fetchall()
        if not rows:
            await interaction.response.send_message(
                "No tasks found. Add one with `/tasks add`.", ephemeral=True
            )
            return
        lines, current = [], None
        for row in rows:
            if row["project"] != current:
                current = row["project"]
                lines.append(f"\n**{current}**")
            mark = "✅" if row["done"] else "⬜"
            lines.append(f"{mark} `#{row['id']}` {row['text']}")
        embed = discord.Embed(
            title="📋 Tasks",
            description="\n".join(lines).strip()[:4000],
            colour=discord.Colour.blurple(),
        )
        await interaction.response.send_message(embed=embed)

    @list_tasks.autocomplete("project")
    async def list_project_autocomplete(self, interaction: discord.Interaction, current: str):
        return await self.project_autocomplete(interaction, current)

    @app_commands.command(name="done", description="Mark a task as finished")
    @app_commands.describe(task_id="The task number, for example 3")
    async def done(self, interaction: discord.Interaction, task_id: int):
        cur = await self.bot.db.execute(
            "UPDATE tasks SET done = 1, done_by = ? WHERE id = ? AND guild_id = ? AND done = 0",
            (interaction.user.id, task_id, interaction.guild_id),
        )
        await self.bot.db.commit()
        if cur.rowcount:
            await interaction.response.send_message(f"✅ Task `#{task_id}` is done.")
        else:
            await interaction.response.send_message(
                f"I found no open task `#{task_id}`.", ephemeral=True
            )

    @app_commands.command(name="remove", description="Delete a task")
    @app_commands.describe(task_id="The task number, for example 3")
    async def remove(self, interaction: discord.Interaction, task_id: int):
        cur = await self.bot.db.execute(
            "DELETE FROM tasks WHERE id = ? AND guild_id = ?", (task_id, interaction.guild_id)
        )
        await self.bot.db.commit()
        if cur.rowcount:
            await interaction.response.send_message(f"Deleted task `#{task_id}`.")
        else:
            await interaction.response.send_message(
                f"I found no task `#{task_id}`.", ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(Tasks(bot))
