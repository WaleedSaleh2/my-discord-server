"""/remind when text: reminders saved in the database, times in Asia/Bahrain."""

import logging
import re
import time
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks

log = logging.getLogger("discord.serverbot.remind")

BAHRAIN = ZoneInfo("Asia/Bahrain")
UNITS = {"s": 1, "m": 60, "h": 3600, "d": 86400}
MIN_SECONDS = 10
MAX_SECONDS = 366 * 86400
LATE_AFTER_SECONDS = 120  # a reminder older than this counts as late


def parse_duration(text):
    """'30m', '2h', '1d' or a mix like '1h30m' -> timedelta, else None."""
    compact = re.sub(r"\s+", "", text.lower())
    if not re.fullmatch(r"(?:\d+[smhd])+", compact):
        return None
    seconds = sum(int(n) * UNITS[u] for n, u in re.findall(r"(\d+)([smhd])", compact))
    return timedelta(seconds=seconds)


def parse_clock(text, now):
    """'21:00', '9pm' or '9:30pm' -> the next such time in Bahrain, else None."""
    match = re.fullmatch(r"(\d{1,2})(?::(\d{2}))?\s*(am|pm)?", text.strip().lower())
    if not match or not (match.group(2) or match.group(3)):
        return None
    hour = int(match.group(1))
    minute = int(match.group(2) or 0)
    meridiem = match.group(3)
    if meridiem:
        if not 1 <= hour <= 12:
            return None
        hour = hour % 12 + (12 if meridiem == "pm" else 0)
    if hour > 23 or minute > 59:
        return None
    local_now = now.astimezone(BAHRAIN)
    target = local_now.replace(hour=hour, minute=minute, second=0, microsecond=0)
    if target <= local_now:
        target += timedelta(days=1)
    return target


def parse_when(text, now):
    """Return the due time (timezone aware) or None if the text is not understood."""
    duration = parse_duration(text)
    if duration is not None:
        return now + duration
    return parse_clock(text, now)


class Remind(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.check_reminders.start()

    async def cog_unload(self):
        self.check_reminders.cancel()

    @app_commands.command(name="remind", description="Remind you later in this channel")
    @app_commands.describe(
        when="In 30m, 2h, 1d, 1h30m, or at a time like 21:00 or 9pm (Bahrain time)",
        text="What to remind you about",
    )
    async def remind(
        self,
        interaction: discord.Interaction,
        when: app_commands.Range[str, 1, 30],
        text: app_commands.Range[str, 1, 500],
    ):
        now = datetime.now(timezone.utc)
        due = parse_when(when, now)
        if due is None:
            await interaction.response.send_message(
                "I did not understand the time. Try `30m`, `2h`, `1d`, `1h30m`, `21:00` or `9pm`.",
                ephemeral=True,
            )
            return
        wait = (due - now).total_seconds()
        if wait < MIN_SECONDS or wait > MAX_SECONDS:
            await interaction.response.send_message(
                "Pick a time between 10 seconds and one year from now.", ephemeral=True
            )
            return
        due_ts = int(due.timestamp())
        await self.bot.db.execute(
            "INSERT INTO reminders (user_id, guild_id, channel_id, due_at, text) "
            "VALUES (?, ?, ?, ?, ?)",
            (interaction.user.id, interaction.guild_id, interaction.channel_id, due_ts, text),
        )
        await self.bot.db.commit()
        await interaction.response.send_message(
            f"⏰ I will remind you <t:{due_ts}:R> (<t:{due_ts}:F>) in this channel.",
            ephemeral=True,
        )

    @tasks.loop(seconds=20)
    async def check_reminders(self):
        now = int(time.time())
        async with self.bot.db.execute(
            "SELECT * FROM reminders WHERE sent = 0 AND due_at <= ? AND guild_id = ? "
            "ORDER BY due_at LIMIT 50",
            (now, self.bot.guild_id),
        ) as cur:
            rows = await cur.fetchall()
        for row in rows:
            await self._deliver(row, now)

    @check_reminders.before_loop
    async def _wait_until_ready(self):
        await self.bot.wait_until_ready()

    async def _deliver(self, row, now):
        late = now - row["due_at"] > LATE_AFTER_SECONDS
        message = f"<@{row['user_id']}> ⏰ {row['text']}"
        if late:
            message += f"\n*(late: this was due <t:{row['due_at']}:R>)*"
        mentions = discord.AllowedMentions(users=[discord.Object(row["user_id"])])
        try:
            channel = self.bot.get_channel(row["channel_id"]) or await self.bot.fetch_channel(
                row["channel_id"]
            )
            await channel.send(message, allowed_mentions=mentions)
        except (discord.Forbidden, discord.NotFound):
            # The channel is gone or hidden from the bot: try a DM instead.
            try:
                user = await self.bot.fetch_user(row["user_id"])
                await user.send(message.replace(f"<@{row['user_id']}> ", ""))
            except discord.HTTPException:
                log.warning("Could not deliver reminder %s", row["id"])
        except discord.HTTPException:
            log.warning("Discord error for reminder %s; will retry", row["id"])
            return
        await self.bot.db.execute("UPDATE reminders SET sent = 1 WHERE id = ?", (row["id"],))
        await self.bot.db.commit()


async def setup(bot):
    await bot.add_cog(Remind(bot))
