"""/steam, /library, /common and the weekly play report.

Each member links their own public Steam profile. The report compares the
total playtime now with the totals saved at the previous report, and is posted
in #game-chat on Friday from 15:00 (Bahrain), or when the bot next runs.
"""

import logging
import time
from datetime import datetime, timedelta
from zoneinfo import ZoneInfo

import discord
from discord import app_commands
from discord.ext import commands, tasks

from steam_api import SteamError

log = logging.getLogger("discord.serverbot.steam")

BAHRAIN = ZoneInfo("Asia/Bahrain")
REPORT_CHANNEL = "game-chat"
REPORT_WEEKDAY = 4  # Friday (Monday is 0)
REPORT_HOUR = 15
# A game counts for /random once the members played it this long in total.
PLAYED_MINUTES = 60
MEDALS = ("🥇", "🥈", "🥉")


def hours(minutes):
    if minutes < 60:
        return f"{minutes} د"
    return f"{minutes / 60:.1f} س".replace(".0 ", " ")


def week_minutes(games, baseline):
    """[(name, minutes)] played since the baseline, most played first."""
    played = []
    for appid, game in games.items():
        if appid in baseline:
            minutes = game["minutes"] - baseline[appid]
        else:
            # New since the baseline (bought or borrowed): at most two weeks' worth.
            minutes = min(game["minutes"], game["two_weeks"])
        if minutes > 0:
            played.append((game["name"], minutes))
    return sorted(played, key=lambda item: -item[1])


def last_report_time(now):
    """The most recent Friday 15:00 at or before now."""
    local = now.astimezone(BAHRAIN)
    due = local.replace(hour=REPORT_HOUR, minute=0, second=0, microsecond=0)
    due -= timedelta(days=(local.weekday() - REPORT_WEEKDAY) % 7)
    return due if due <= local else due - timedelta(days=7)


async def linked(bot, guild_id):
    async with bot.db.execute(
        "SELECT * FROM steam_links WHERE guild_id = ? ORDER BY linked_at", (guild_id,)
    ) as cur:
        return await cur.fetchall()


async def libraries(bot, guild_id):
    """([(row, games)], [rows that could not be read]) for the linked members."""
    found, failed = [], []
    for row in await linked(bot, guild_id):
        try:
            found.append((row, await bot.steam.games(row["steam_id"])))
        except SteamError as error:
            log.warning("Could not read the library of %s: %s", row["persona"], error)
            failed.append(row)
    return found, failed


async def played_names(bot, guild_id):
    """Steam games the members really play, for /random (hidden ones left out)."""
    if not bot.steam.configured:
        return []
    found, _failed = await libraries(bot, guild_id)
    totals = {}
    for _row, games in found:
        for game in games.values():
            totals[game["name"]] = totals.get(game["name"], 0) + game["minutes"]
    async with bot.db.execute(
        "SELECT name FROM steam_hidden WHERE guild_id = ?", (guild_id,)
    ) as cur:
        hidden = {row["name"].casefold() for row in await cur.fetchall()}
    return sorted(
        (name for name, minutes in totals.items()
         if minutes >= PLAYED_MINUTES and name.casefold() not in hidden),
        key=str.casefold,
    )


def member_name(guild, row):
    member = guild.get_member(row["user_id"])
    return discord.utils.escape_markdown(member.display_name if member else row["persona"])


def game_lines(items):
    return "\n".join(
        f"`{hours(minutes):>7}`  {discord.utils.escape_markdown(name)}" for name, minutes in items
    )


@app_commands.guild_only()
class SteamLink(commands.GroupCog, name="steam", description="Link your Steam account"):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        self.weekly.start()

    async def cog_unload(self):
        self.weekly.cancel()

    async def _save_baseline(self, guild_id, user_id, games):
        await self.bot.db.execute(
            "DELETE FROM steam_baseline WHERE guild_id = ? AND user_id = ?", (guild_id, user_id)
        )
        await self.bot.db.executemany(
            "INSERT INTO steam_baseline (guild_id, user_id, appid, minutes) VALUES (?, ?, ?, ?)",
            [(guild_id, user_id, appid, g["minutes"]) for appid, g in games.items()],
        )
        await self.bot.db.execute(
            "UPDATE steam_links SET baseline_at = ? WHERE guild_id = ? AND user_id = ?",
            (int(time.time()), guild_id, user_id),
        )

    async def _baseline(self, guild_id, user_id):
        async with self.bot.db.execute(
            "SELECT appid, minutes FROM steam_baseline WHERE guild_id = ? AND user_id = ?",
            (guild_id, user_id),
        ) as cur:
            return {row["appid"]: row["minutes"] for row in await cur.fetchall()}

    @app_commands.command(name="link", description="Link your public Steam profile")
    @app_commands.describe(profile="The link to your Steam profile page")
    async def link(self, interaction: discord.Interaction, profile: app_commands.Range[str, 2, 200]):
        await interaction.response.defer(ephemeral=True)
        try:
            steam_id, persona = await self.bot.steam.resolve(profile)
            games = await self.bot.steam.games(steam_id, fresh=True)
        except SteamError as error:
            await interaction.followup.send(str(error), ephemeral=True)
            return
        guild_id, user_id, now = interaction.guild_id, interaction.user.id, int(time.time())
        await self.bot.db.execute(
            "INSERT OR REPLACE INTO steam_links "
            "(guild_id, user_id, steam_id, persona, linked_at, baseline_at) VALUES (?, ?, ?, ?, ?, ?)",
            (guild_id, user_id, steam_id, persona, now, now),
        )
        await self._save_baseline(guild_id, user_id, games)
        # So the first report waits for the next Friday.
        await self.bot.db.execute(
            "INSERT OR IGNORE INTO steam_reports (guild_id, posted_at) VALUES (?, ?)", (guild_id, now)
        )
        await self.bot.db.commit()
        owned = sum(1 for g in games.values() if g["owned"])
        text = f"تم ربط **{discord.utils.escape_markdown(persona)}**، عندك {owned} لعبة."
        if games and not any(g["minutes"] for g in games.values()):
            text += "\nوقت اللعب مخفي، فما راح تنحسب ساعاتك. ألغِ إخفاءه من إعدادات الخصوصية."
        await interaction.followup.send(text, ephemeral=True)

    @app_commands.command(name="unlink", description="Remove your Steam link and its saved playtime")
    async def unlink(self, interaction: discord.Interaction):
        key = (interaction.guild_id, interaction.user.id)
        await self.bot.db.execute("DELETE FROM steam_baseline WHERE guild_id = ? AND user_id = ?", key)
        cur = await self.bot.db.execute("DELETE FROM steam_links WHERE guild_id = ? AND user_id = ?", key)
        await self.bot.db.commit()
        text = "انحذف الربط." if cur.rowcount else "ما عندك حساب مربوط."
        await interaction.response.send_message(text, ephemeral=True)

    async def _report(self, guild):
        """(embeds, [(user_id, games)] read) since each member's baseline."""
        found, failed = await libraries(self.bot, guild.id)
        results, since = [], int(time.time())
        for row, games in found:
            baseline = await self._baseline(guild.id, row["user_id"])
            results.append((member_name(guild, row), week_minutes(games, baseline)))
            since = min(since, row["baseline_at"])
        results.sort(key=lambda r: -sum(m for _n, m in r[1]))

        totals = {}
        for _name, played in results:
            for game, minutes in played:
                totals[game] = totals.get(game, 0) + minutes
        top = sorted(totals.items(), key=lambda item: -item[1])[:5]

        header = discord.Embed(
            title="🎮 ملخص اللعب",
            description=f"من <t:{since}:D> إلى <t:{int(time.time())}:D>",
            colour=discord.Colour.green(),
        )
        if top:
            header.add_field(name="أكثر الألعاب", value=game_lines(top)[:1024], inline=False)
        else:
            header.description += "\nما أحد لعب على ستيم في هذي الفترة."
        embeds = [header]
        for place, (name, played) in enumerate(r for r in results if r[1]):
            medal = MEDALS[place] if place < len(MEDALS) else "🎯"
            total = sum(m for _g, m in played)
            embeds.append(discord.Embed(
                title=f"{medal} {name}  •  {hours(total)}"[:256],
                description=game_lines(played[:5])[:1000],
                colour=discord.Colour.blurple(),
            ))
        if failed:
            header.set_footer(text="تعذّرت قراءة: " + "، ".join(r["persona"] for r in failed))
        return embeds[:10], [(row["user_id"], games) for row, games in found]

    @app_commands.command(name="week", description="Show what we played since the last weekly report")
    async def week(self, interaction: discord.Interaction):
        await interaction.response.defer()
        if not await linked(self.bot, interaction.guild_id):
            await interaction.followup.send("ما أحد ربط حسابه. استخدم `/steam link`.")
            return
        embeds, _read = await self._report(interaction.guild)
        await interaction.followup.send(embeds=embeds)

    @tasks.loop(minutes=15)
    async def weekly(self):
        guild = self.bot.get_guild(self.bot.guild_id)
        if guild is None or not self.bot.steam.configured:
            return
        async with self.bot.db.execute(
            "SELECT posted_at FROM steam_reports WHERE guild_id = ?", (guild.id,)
        ) as cur:
            row = await cur.fetchone()
        if row is None or row["posted_at"] >= last_report_time(datetime.now(BAHRAIN)).timestamp():
            return
        channel = discord.utils.get(guild.text_channels, name=REPORT_CHANNEL)
        if channel is None:
            log.warning("There is no #%s channel for the weekly report", REPORT_CHANNEL)
            return
        embeds, read = await self._report(guild)
        if not read:
            return  # Steam could not be read: try again later
        try:
            await channel.send(embeds=embeds)
        except discord.HTTPException:
            log.warning("Could not post the weekly report; will retry")
            return
        for user_id, games in read:
            await self._save_baseline(guild.id, user_id, games)
        await self.bot.db.execute(
            "UPDATE steam_reports SET posted_at = ? WHERE guild_id = ?", (int(time.time()), guild.id)
        )
        await self.bot.db.commit()

    @weekly.before_loop
    async def _wait_until_ready(self):
        await self.bot.wait_until_ready()


class SteamLibrary(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="library", description="The most played Steam games, ours or one member's")
    @app_commands.describe(member="Show only this member")
    @app_commands.guild_only()
    async def library(self, interaction: discord.Interaction, member: discord.Member | None = None):
        await interaction.response.defer()
        found, _failed = await libraries(self.bot, interaction.guild_id)
        if member is not None:
            found = [(row, games) for row, games in found if row["user_id"] == member.id]
        if not found:
            await interaction.followup.send("ما في حساب مربوط. استخدم `/steam link`.")
            return
        totals, owned = {}, set()
        for _row, games in found:
            for appid, game in games.items():
                totals[game["name"]] = totals.get(game["name"], 0) + game["minutes"]
                if game["owned"]:
                    owned.add(appid)
        top = sorted(totals.items(), key=lambda item: -item[1])[:15]
        who = member_name(interaction.guild, found[0][0]) if member else "مكتبتنا"
        embed = discord.Embed(
            title=f"📚 {who}",
            description=f"عدد الألعاب: **{len(owned)}**\n\n**الأكثر لعبًا**\n{game_lines(top)}"[:4000],
            colour=discord.Colour.blue(),
        )
        await interaction.followup.send(embed=embed)

    @app_commands.command(name="common", description="Games that every linked member owns")
    @app_commands.guild_only()
    async def common(self, interaction: discord.Interaction):
        await interaction.response.defer()
        found, _failed = await libraries(self.bot, interaction.guild_id)
        if len(found) < 2:
            await interaction.followup.send("يحتاج حسابين مربوطين على الأقل. استخدم `/steam link`.")
            return
        shared = set.intersection(*({a for a, g in games.items() if g["owned"]} for _r, games in found))
        ranked = sorted(
            ((found[0][1][a]["name"], sum(games[a]["minutes"] for _r, games in found)) for a in shared),
            key=lambda item: -item[1],
        )
        names = "، ".join(member_name(interaction.guild, row) for row, _g in found)
        body = game_lines(ranked[:25]) if ranked else "ما في لعبة يملكها الكل."
        embed = discord.Embed(
            title=f"🤝 ألعاب يملكها الكل: {len(ranked)}",
            description=f"{names}\n\n{body}"[:4000],
            colour=discord.Colour.gold(),
        )
        await interaction.followup.send(embed=embed)


async def setup(bot):
    await bot.add_cog(SteamLink(bot))
    await bot.add_cog(SteamLibrary(bot))
