"""/help: a short guide to every command, written for the server members (Arabic).

Keep this text in step with the commands. The same text is meant to be
pinned in the general channel (Phase 5 of PLAN.md).
"""

import discord
from discord import app_commands
from discord.ext import commands

TITLE = "📖 دليل أوامر البوت"

INTRO = "اكتب `/` في أي قناة واختر الأمر. الأوامر الأساسية:"

FIELDS = (
    (
        "🎮 الألعاب",
        "`/play game time` يسأل الشلة مين جاي للعب وينبّه Gamers. اضغط In أو Maybe أو Out.\n"
        "`/random pick` يختار لعبة من قائمتنا. وللقائمة: `/random add` و`/random list` و`/random remove`.\n"
        "`/backlog add` ألعاب نبي نجربها، و`/backlog vote` للتصويت، و`/backlog list` للترتيب.\n"
        "`/teams` يقسّم اللي في الروم الصوتي فريقين. أو اكتب `names:` أسماء بينها فاصلة.\n"
        "`/poll question options` تصويت سريع، الخيارات بينها فاصلة (من 2 إلى 5).",
    ),
    (
        "⏰ الوقت",
        "`/remind when text` تذكير في نفس القناة. مثال: `/remind 30m اتصل بأحمد` أو `/remind 9pm مباراة`. "
        "الوقت بتوقيت البحرين.\n"
        "`/focus start` مؤقت تركيز (25 دقيقة افتراضيًا) ينبّهك لما يخلص. `/focus stop` للإلغاء.",
    ),
    (
        "💻 الشغل والبرمجة",
        "`/tasks add project text` مهمة جديدة لمشروع. `/tasks list` للعرض و`/tasks done task_id` للإنجاز.\n"
        "`/note add text tag` احفظ رابط أو ملاحظة للكل. `/note search query` للبحث.",
    ),
    (
        "🔧 أخرى",
        "`/ping` يتأكد أن البوت شغّال. `/help` يعرض هذا الدليل.",
    ),
)

FOOTER = "البوت يشتغل من جهاز صاحب السيرفر. إذا ما ردّت الأوامر فالبوت طافي."


def build_embed():
    embed = discord.Embed(title=TITLE, description=INTRO, colour=discord.Colour.blurple())
    for name, value in FIELDS:
        embed.add_field(name=name, value=value, inline=False)
    embed.set_footer(text=FOOTER)
    return embed


class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all bot commands and how to use them")
    async def help(self, interaction: discord.Interaction):
        await interaction.response.send_message(embed=build_embed(), ephemeral=True)


async def setup(bot):
    await bot.add_cog(Help(bot))
