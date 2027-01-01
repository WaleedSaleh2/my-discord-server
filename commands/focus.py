"""/focus: a focus timer (Pomodoro). It is a reminder of kind "focus", so it
survives a restart and is delivered by the reminder loop in remind.py."""

import time
from typing import Optional

import discord
from discord import app_commands
from discord.ext import commands


@app_commands.guild_only()
class Focus(commands.GroupCog, name="focus", description="Focus timer for working or coding"):
    def __init__(self, bot):
        self.bot = bot

    async def _active(self, user_id):
        async with self.bot.db.execute(
            "SELECT id, due_at FROM reminders WHERE user_id = ? AND kind = 'focus' AND sent = 0",
            (user_id,),
        ) as cur:
            return await cur.fetchone()

    @app_commands.command(name="start", description="Start a focus session")
    @app_commands.describe(
        minutes="How long (1 to 180, default 25)",
        goal="Optional: what you want to get done",
    )
    async def start(
        self,
        interaction: discord.Interaction,
        minutes: app_commands.Range[int, 1, 180] = 25,
        goal: Optional[app_commands.Range[str, 1, 200]] = None,
    ):
        active = await self._active(interaction.user.id)
        if active:
            await interaction.response.send_message(
                f"You are already focusing until <t:{active['due_at']}:t>. "
                "Use `/focus stop` to cancel it.",
                ephemeral=True,
            )
            return
        due = int(time.time()) + minutes * 60
        text = "🎯 Focus session finished. Take a break!"
        if goal:
            text += f"\nGoal: {goal}"
        await self.bot.db.execute(
            "INSERT INTO reminders (user_id, guild_id, channel_id, due_at, text, kind) "
            "VALUES (?, ?, ?, ?, ?, 'focus')",
            (interaction.user.id, interaction.guild_id, interaction.channel_id, due, text),
        )
        await self.bot.db.commit()
        message = (
            f"🎯 {interaction.user.mention} is focusing for **{minutes} min** "
            f"(until <t:{due}:t>)."
        )
        if goal:
            message += f"\nGoal: {goal}"
        await interaction.response.send_message(message)

    @app_commands.command(name="stop", description="Cancel your focus session")
    async def stop(self, interaction: discord.Interaction):
        cur = await self.bot.db.execute(
            "DELETE FROM reminders WHERE user_id = ? AND kind = 'focus' AND sent = 0",
            (interaction.user.id,),
        )
        await self.bot.db.commit()
        if cur.rowcount:
            await interaction.response.send_message("Your focus session is cancelled.", ephemeral=True)
        else:
            await interaction.response.send_message(
                "You have no focus session running.", ephemeral=True
            )


async def setup(bot):
    await bot.add_cog(Focus(bot))
