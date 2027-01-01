"""/invite and the welcome: one-use invites that give roles when the friend joins.

How it works
- /invite create makes a single-use invite (it expires after a few days) and
  remembers which roles it stands for.
- When someone joins, the bot finds which of its own invites was just used
  (a single-use invite disappears from the server's invite list once used),
  gives that friend the roles, and welcomes them in #general.
- The roles it can give are fixed in ROLE_SETS below (Crew, and optionally
  Gamers and Devs). It never gives any other role.
- If it cannot tell which invite was used (two friends joined together, or the
  invite was not made by /invite create), it gives nothing and tells the owner,
  so roles are then given by hand. It never guesses.
"""

import asyncio
import logging
import time

import discord
from discord import app_commands
from discord.ext import commands

import config

log = logging.getLogger("discord.serverbot")

# Slack for clock differences when deciding that an invite has expired.
EXPIRY_SLACK = 120


def role_names(devs, gamers):
    """The roles an invite stands for. Crew is always included."""
    names = [config.CREW_ROLE]
    if gamers:
        names.append(config.GAMERS_ROLE)
    if devs:
        names.append(config.DEVS_ROLE)
    return names


def gone_invites(pending, live_codes, now):
    """Pending invites that no longer exist on the server but have not expired."""
    return [
        row for row in pending
        if row["code"] not in live_codes and now <= row["expires_at"] + EXPIRY_SLACK
    ]


def find_used_invite(pending, live_codes, now):
    """Pick the invite that was just used, or None when it is not certain.

    pending: rows of invites made by /invite create and not yet used.
    live_codes: codes that still exist in the server's invite list.
    An invite that is gone and has not expired was used (or deleted by hand).
    Exactly one such invite is needed: with none or several we do not guess.
    """
    gone = gone_invites(pending, live_codes, now)
    return gone[0] if len(gone) == 1 else None


def welcome_embed(member, channels, devs):
    """The welcome card. `channels` maps a name to a channel.

    It is an embed, not plain text: Arabic and English mixed on one line come
    out scrambled in Discord, so every command sits on its own line.
    """

    def mention(name):
        channel = channels.get(name)
        return channel.mention if channel else f"#{name}"

    muted = ["free-games", "game-updates"]
    if devs:
        muted += ["tech-news", "ai-news", "github"]

    embed = discord.Embed(
        title="🎮 أهلًا بك في Respawn HQ",
        description=f"نورتنا يا **{member.display_name}**! هذي أول خطواتك:",
        colour=discord.Colour.green(),
    )
    embed.add_field(
        name="📖 1) تعرّف على البوت",
        value="اكتب هذا الأمر لتشوف كل الأوامر:\n`/help`",
        inline=False,
    )
    embed.add_field(
        name="🎮 2) العب مع الربع",
        value=f"أعلن عن جلسة لعب في {mention('plans')} بهذا الأمر:\n`/play`",
        inline=False,
    )
    embed.add_field(
        name="🔗 3) اربط حسابك في ستيم",
        value=(
            "عشان تدخل ألعابك معنا، اكتب هذا الأمر والصق رابط ملفك:\n`/steam link`"
            "\n\nقبلها، من إعدادات الخصوصية في ستيم، خلِّ هذا Public:\n`Game details`"
        ),
        inline=False,
    )
    embed.add_field(
        name="🔕 4) اكتم قنوات الأخبار",
        value=(
            "هذي القنوات للأخبار فقط، وكتمها يريحك من الإشعارات:\n"
            + "\n".join(f"• {mention(n)}" for n in muted)
            + "\n\nكليك يمين على القناة، ثم اختر:\n`Mute Channel`"
        ),
        inline=False,
    )
    icon = member.guild.icon
    if icon is not None:
        embed.set_thumbnail(url=icon.url)
    return embed


@app_commands.default_permissions(manage_guild=True)
class Invite(commands.GroupCog, name="invite", description="One-use invites that give roles"):
    def __init__(self, bot):
        self.bot = bot

    # ---- /invite create, /invite list (for the owner) ----------------------

    @staticmethod
    def _allowed(interaction):
        return interaction.user.guild_permissions.manage_guild

    @app_commands.command(name="create", description="Make a one-use invite that gives roles on joining")
    @app_commands.describe(
        for_whom="Who it is for (only a label, so you remember)",
        devs="Also give the Devs role (can see DEV AND WORK)",
        gamers="Also give the Gamers role (mentioned by /play)",
        days="Days until the invite expires (1 to 7)",
    )
    async def create(
        self,
        interaction: discord.Interaction,
        for_whom: app_commands.Range[str, 1, 40],
        devs: bool = False,
        gamers: bool = True,
        days: app_commands.Range[int, 1, 7] = 2,
    ):
        if not self._allowed(interaction):
            await interaction.response.send_message("هذا الأمر للمشرف فقط.", ephemeral=True)
            return
        guild = interaction.guild
        channel = discord.utils.get(guild.text_channels, name="general")
        if channel is None:
            await interaction.response.send_message("ما لقيت القناة general.", ephemeral=True)
            return
        names = role_names(devs, gamers)
        missing = [n for n in names if discord.utils.get(guild.roles, name=n) is None]
        if missing:
            await interaction.response.send_message(
                f"هذه الأدوار غير موجودة: {', '.join(missing)}. شغّل setup_server.py أولًا.",
                ephemeral=True,
            )
            return

        max_age = days * 24 * 3600
        try:
            invite = await channel.create_invite(
                max_age=max_age, max_uses=1, unique=True,
                reason=f"/invite create for {for_whom}",
            )
        except discord.Forbidden:
            await interaction.response.send_message(
                "ما عندي صلاحية إنشاء دعوات. أعطِ دور ServerBot صلاحية Create Invite.",
                ephemeral=True,
            )
            return

        await self.bot.db.execute(
            "INSERT INTO invite_roles (code, guild_id, label, devs, gamers, created_by, expires_at) "
            "VALUES (?, ?, ?, ?, ?, ?, ?)",
            (invite.code, guild.id, for_whom, int(devs), int(gamers),
             interaction.user.id, int(time.time()) + max_age),
        )
        await self.bot.db.commit()

        await interaction.response.send_message(
            f"رابط دعوة لـ **{for_whom}**، مرة وحدة، وينتهي بعد {days} يوم:\n"
            f"{invite.url}\n"
            f"الأدوار عند الدخول: {', '.join(names)}.\n"
            "أرسله له بشكل خاص. هذه الرسالة ما يشوفها غيرك.",
            ephemeral=True,
        )

    @app_commands.command(name="list", description="Invites made by /invite create that nobody used yet")
    async def list_pending(self, interaction: discord.Interaction):
        if not self._allowed(interaction):
            await interaction.response.send_message("هذا الأمر للمشرف فقط.", ephemeral=True)
            return
        now = int(time.time())
        async with self.bot.db.execute(
            "SELECT label, devs, gamers, expires_at FROM invite_roles "
            "WHERE guild_id = ? AND claimed_by IS NULL AND expires_at > ? ORDER BY expires_at",
            (interaction.guild.id, now),
        ) as cur:
            rows = await cur.fetchall()
        if not rows:
            await interaction.response.send_message("ما في دعوات معلّقة.", ephemeral=True)
            return
        lines = [
            f"• **{r['label']}** ({', '.join(role_names(r['devs'], r['gamers']))}) "
            f"ينتهي <t:{r['expires_at']}:R>"
            for r in rows
        ]
        await interaction.response.send_message("\n".join(lines), ephemeral=True)

    @app_commands.command(name="preview", description="Show the welcome message as a new member would see it")
    @app_commands.describe(devs="Show the version for a member who also has the Devs role")
    async def preview(self, interaction: discord.Interaction, devs: bool = False):
        if not self._allowed(interaction):
            await interaction.response.send_message("هذا الأمر للمشرف فقط.", ephemeral=True)
            return
        channels = {c.name: c for c in interaction.guild.text_channels}
        # Only you see it, and nobody is pinged.
        await interaction.response.send_message(
            "معاينة رسالة الترحيب (ما تُرسل لأحد):",
            embed=welcome_embed(interaction.user, channels, devs),
            ephemeral=True,
        )

    # ---- the join ----------------------------------------------------------

    @commands.Cog.listener()
    async def on_member_join(self, member):
        if member.guild.id != self.bot.guild_id or member.bot:
            return
        try:
            await self._welcome_and_roles(member)
        except Exception:
            # Never let a problem here hide the member's join from the log.
            log.exception("Invite handling failed for %s", member)
            await self._tell_owner(member.guild, f"صار خطأ وأنا أعطي {member} أدواره. أعطه الأدوار يدويًا.")

    async def _pending(self, guild):
        async with self.bot.db.execute(
            "SELECT code, label, devs, gamers, expires_at FROM invite_roles "
            "WHERE guild_id = ? AND claimed_by IS NULL",
            (guild.id,),
        ) as cur:
            return await cur.fetchall()

    async def _welcome_and_roles(self, member):
        guild = member.guild
        pending = await self._pending(guild)
        if not pending:
            await self._tell_owner(
                guild, f"**{member}** دخل من دعوة ما سوّيتها بـ /invite create، فما أعطيته أدوارًا. أعطه إياها يدويًا."
            )
            return

        row = None
        for attempt in range(2):
            live = {i.code for i in await guild.invites()}
            row = find_used_invite(pending, live, int(time.time()))
            if row is not None:
                break
            if attempt == 0:
                await asyncio.sleep(3)  # the invite can vanish a moment after the join
        if row is None:
            # Close the invites that vanished, so they do not make every later
            # join look uncertain too (for example one deleted by hand).
            await self.bot.db.executemany(
                "UPDATE invite_roles SET claimed_by = 0 WHERE code = ?",
                [(r["code"],) for r in gone_invites(pending, live, int(time.time()))],
            )
            await self.bot.db.commit()
            await self._tell_owner(
                guild,
                f"**{member}** دخل وما قدرت أعرف أي دعوة استخدم (ربما دخل أكثر من واحد معًا). "
                "ما أعطيته أدوارًا. أعطه إياها يدويًا.",
            )
            return

        names = role_names(row["devs"], row["gamers"])
        roles = [discord.utils.get(guild.roles, name=n) for n in names]
        if any(r is None for r in roles):
            await self._tell_owner(guild, f"أدوار ناقصة لـ **{member}**. أعطه الأدوار يدويًا.")
            return
        try:
            await member.add_roles(*roles, reason=f"/invite create for {row['label']}")
        except discord.Forbidden:
            await self._tell_owner(
                guild, f"ما قدرت أعطي **{member}** أدواره (لازم صلاحية Manage Roles ودور ServerBot فوق الأدوار)."
            )
            return

        await self.bot.db.execute(
            "UPDATE invite_roles SET claimed_by = ? WHERE code = ?", (member.id, row["code"])
        )
        await self.bot.db.commit()
        log.info("Gave %s the roles %s (invite for %s)", member, ", ".join(names), row["label"])

        general = discord.utils.get(guild.text_channels, name="general")
        if general is not None:
            channels = {c.name: c for c in guild.text_channels}
            # The mention alone sits outside the card so the member gets a ping.
            await general.send(
                member.mention,
                embed=welcome_embed(member, channels, bool(row["devs"])),
                allowed_mentions=discord.AllowedMentions(users=[member]),
            )

    async def _tell_owner(self, guild, text):
        owner = guild.owner or await self.bot.fetch_user(guild.owner_id)
        try:
            await owner.send(f"🔔 {text}")
        except discord.HTTPException:
            log.warning("Could not DM the owner: %s", text)


async def setup(bot):
    await bot.add_cog(Invite(bot))
