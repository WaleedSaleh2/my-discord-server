"""/poll question options: a quick vote with one button per option."""

import json

import discord
from discord import app_commands
from discord.ext import commands

MAX_OPTIONS = 5
BAR_WIDTH = 10


async def fetch_counts(db, message_id, option_count):
    async with db.execute(
        "SELECT option_idx, COUNT(*) AS n FROM poll_votes WHERE message_id = ? GROUP BY option_idx",
        (message_id,),
    ) as cur:
        rows = await cur.fetchall()
    counts = [0] * option_count
    for row in rows:
        if 0 <= row["option_idx"] < option_count:
            counts[row["option_idx"]] = row["n"]
    return counts


def make_embed(question, options, counts):
    total = sum(counts)
    lines = []
    for label, n in zip(options, counts):
        share = n / total if total else 0
        bar = "█" * round(share * BAR_WIDTH) + "░" * (BAR_WIDTH - round(share * BAR_WIDTH))
        lines.append(f"**{label}**\n{bar} {n} ({share:.0%})")
    embed = discord.Embed(
        title=f"📊 {question}",
        description="\n\n".join(lines),
        colour=discord.Colour.blurple(),
    )
    embed.set_footer(text=f"{total} vote(s). Press a button to vote or change your vote.")
    return embed


class PollView(discord.ui.View):
    """One button per option. The custom_ids (poll:0, poll:1, ...) are fixed and
    the message id is read from the click, so the buttons survive a restart."""

    def __init__(self, bot, labels):
        super().__init__(timeout=None)
        self.bot = bot
        for i, label in enumerate(labels):
            button = discord.ui.Button(
                label=label[:80] or f"Option {i + 1}",
                style=discord.ButtonStyle.primary,
                custom_id=f"poll:{i}",
            )
            button.callback = self._make_callback(i)
            self.add_item(button)

    def _make_callback(self, index):
        async def callback(interaction: discord.Interaction):
            await self._vote(interaction, index)

        return callback

    async def _vote(self, interaction, index):
        db = self.bot.db
        message_id = interaction.message.id
        async with db.execute(
            "SELECT question, options FROM polls WHERE message_id = ?", (message_id,)
        ) as cur:
            poll = await cur.fetchone()
        if poll is None:
            await interaction.response.send_message(
                "I do not know this poll any more.", ephemeral=True
            )
            return
        options = json.loads(poll["options"])
        if index >= len(options):
            await interaction.response.send_message("That option does not exist.", ephemeral=True)
            return
        await db.execute(
            "INSERT INTO poll_votes (message_id, user_id, option_idx) VALUES (?, ?, ?) "
            "ON CONFLICT (message_id, user_id) DO UPDATE SET option_idx = excluded.option_idx",
            (message_id, interaction.user.id, index),
        )
        await db.commit()
        counts = await fetch_counts(db, message_id, len(options))
        await interaction.response.edit_message(embed=make_embed(poll["question"], options, counts))


class Poll(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    async def cog_load(self):
        # Re-attach the buttons of old polls after a restart (labels do not matter here).
        self.bot.add_view(PollView(self.bot, [""] * MAX_OPTIONS))

    @app_commands.command(name="poll", description="Start a quick vote")
    @app_commands.describe(
        question="What are we voting on?",
        options="2 to 5 options separated by commas, for example: Rocket League, Minecraft, Valorant",
    )
    @app_commands.guild_only()
    async def poll(
        self,
        interaction: discord.Interaction,
        question: app_commands.Range[str, 1, 200],
        options: app_commands.Range[str, 1, 400],
    ):
        labels = [o.strip() for o in options.split(",") if o.strip()]
        if not 2 <= len(labels) <= MAX_OPTIONS:
            await interaction.response.send_message(
                f"Give me 2 to {MAX_OPTIONS} options separated by commas.", ephemeral=True
            )
            return
        embed = make_embed(question, labels, [0] * len(labels))
        await interaction.response.send_message(embed=embed, view=PollView(self.bot, labels))
        message = await interaction.original_response()
        await self.bot.db.execute(
            "INSERT INTO polls (message_id, guild_id, channel_id, creator_id, question, options) "
            "VALUES (?, ?, ?, ?, ?, ?)",
            (message.id, interaction.guild_id, interaction.channel_id,
             interaction.user.id, question, json.dumps(labels)),
        )
        await self.bot.db.commit()


async def setup(bot):
    await bot.add_cog(Poll(bot))
