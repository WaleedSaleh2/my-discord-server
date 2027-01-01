"""/ping: check that the bot is alive."""

from discord import app_commands
from discord.ext import commands


class Ping(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="ping", description="Check that the bot is alive")
    async def ping(self, interaction):
        ms = round(self.bot.latency * 1000)
        await interaction.response.send_message(f"Pong! {ms} ms", ephemeral=True)


async def setup(bot):
    await bot.add_cog(Ping(bot))
