"""/play game time: ask who is in, with In / Maybe / Out buttons."""

import discord
from discord import app_commands
from discord.ext import commands

CHOICES = (("in", "✅ In"), ("maybe", "🤔 Maybe"), ("out", "❌ Out"))


async def fetch_votes(db, message_id):
    async with db.execute(
        "SELECT user_id, choice FROM plan_votes WHERE message_id = ? ORDER BY rowid",
        (message_id,),
    ) as cur:
        rows = await cur.fetchall()
    votes = {key: [] for key, _ in CHOICES}
    for row in rows:
        votes[row["choice"]].append(row["user_id"])
    return votes


def make_embed(game, when_text, creator_id, votes):
    embed = discord.Embed(
        title=f"🎮 {game}",
        description=f"⏰ **{when_text}**\nStarted by <@{creator_id}>",
        colour=discord.Colour.blurple(),
    )
    for key, label in CHOICES:
        ids = votes[key]
        embed.add_field(
            name=f"{label} ({len(ids)})",
            value="\n".join(f"<@{i}>" for i in ids) or "—",
            inline=True,
        )
    return embed


class PlanView(discord.ui.View):
    """Persistent buttons: the custom_ids are fixed, and the message id is
    read from the click, so the buttons keep working after a restart."""

    def __init__(self, bot):
        super().__init__(timeout=None)
        self.bot = bot

    async def _vote(self, interaction, choice):
        db = self.bot.db
        message_id = interaction.message.id
        async with db.execute(
            "SELECT game, when_text, creator_id FROM plans WHERE message_id = ?",
            (message_id,),
        ) as cur:
            plan = await cur.fetchone()
        if plan is None:
            await interaction.response.send_message(
                "I do not know this plan any more.", ephemeral=True
            )
            return
        await db.execute(
            "INSERT INTO plan_votes (message_id, user_id, choice) VALUES (?, ?, ?) "
            "ON CONFLICT (message_id, user_id) DO UPDATE SET choice = excluded.choice",
            (message_id, interaction.user.id, choice),
        )
        await db.commit()
        votes = await fetch_votes(db, message_id)
        embed = make_embed(plan["game"], plan["when_text"], plan["creator_id"], votes)
        await interaction.response.edit_message(embed=embed)

    @discord.ui.button(label="In", style=discord.ButtonStyle.success, custom_id="play:in")
    async def btn_in(self, interaction, button):
        await self._vote(interaction, "in")

    @discord.ui.button(label="Maybe", style=discord.ButtonStyle.secondary, custom_id="play:maybe")
    async def btn_maybe(self, interaction, button):
        await self._vote(interaction, "maybe")

    @discord.ui.button(label="Out", style=discord.ButtonStyle.danger, custom_id="play:out")
    async def btn_out(self, interaction, button):
        await self._vote(interaction, "out")


class Play(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        # Re-attach the buttons of old messages after a restart.
        self.bot.add_view(PlanView(self.bot))

    @app_commands.command(name="play", description="Ask who is in for a game")
    @app_commands.describe(game="What we are playing", time="When, for example 9pm or tonight")
    @app_commands.guild_only()
    async def play(
        self,
        interaction: discord.Interaction,
        game: app_commands.Range[str, 1, 100],
        time: app_commands.Range[str, 1, 50],
    ):
        role = discord.utils.get(interaction.guild.roles, name="Gamers")
        embed = make_embed(game, time, interaction.user.id, {k: [] for k, _ in CHOICES})
        mentions = (
            discord.AllowedMentions(roles=[role]) if role else discord.AllowedMentions.none()
        )
        await interaction.response.send_message(
            content=role.mention if role else None,
            embed=embed,
            view=PlanView(self.bot),
            allowed_mentions=mentions,
        )
        message = await interaction.original_response()
        await self.bot.db.execute(
            "INSERT INTO plans (message_id, guild_id, channel_id, creator_id, game, when_text) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (message.id, interaction.guild_id, interaction.channel_id,
             interaction.user.id, game, time),
        )
        await self.bot.db.commit()


async def setup(bot):
    await bot.add_cog(Play(bot))
