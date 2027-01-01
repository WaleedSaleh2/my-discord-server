"""/help: the guide to every command, written for the server members (Arabic).

- /help shows every command grouped by category, one line each.
- /help command:<name> shows one command in full: each sub-command, what every
  field means, examples and notes.

Layout rule: Arabic and English do not mix well on one line in Discord, so the
English syntax and examples always sit on their own lines.

GUIDE is the only place to edit. When you add a command, add an Entry here:
bot.py warns in the log if a command has no entry.
as_text() gives a plain-text version to pin in the general channel (Phase 5).
"""

from dataclasses import dataclass, field

import discord
from discord import app_commands
from discord.ext import commands

INTRO = "اكتب `/` في أي قناة واختر الأمر من القائمة، والبوت يسألك عن البيانات خانة خانة."
DETAIL_HINT = "لتفاصيل أي أمر (أوامره الفرعية وأمثلة)، اكتب:\n`/help command:play`"
FOOTER = "البوت يشتغل من جهاز صاحب السيرفر. إذا ما ردّت الأوامر فالبوت طافي."

# key -> (title, colour)
CATEGORIES = {
    "games": ("🎮 الألعاب", discord.Colour.green()),
    "time": ("⏰ الوقت", discord.Colour.orange()),
    "work": ("💻 الشغل والبرمجة", discord.Colour.blue()),
    "other": ("🔧 أخرى", discord.Colour.light_grey()),
}


@dataclass(frozen=True)
class Entry:
    name: str  # the command, without the slash
    icon: str
    category: str
    summary: str  # one Arabic line
    usage: tuple  # ((syntax, Arabic explanation), ...)
    examples: tuple = ()
    notes: tuple = field(default_factory=tuple)


GUIDE = (
    Entry(
        "play", "🎮", "games",
        "اسأل الربع مين جاي للعب، والكل يرد بالأزرار.",
        (("/play game:<name> time:<when>", "يرسل رسالة فيها اللعبة والوقت وأزرار الرد."),),
        ("/play game:Rocket League time:9pm",),
        (
            "ثلاثة أزرار للرد، وتقدر تغيّر ردّك بأي وقت:",
            "✅ In · 🤔 Maybe · ❌ Out",
            "الأزرار تبقى شغّالة حتى بعد إعادة تشغيل البوت.",
            "الرسالة تنبّه أصحاب الدور Gamers.",
        ),
    ),
    Entry(
        "random", "🎲", "games",
        "قائمة ألعابنا، واختيار لعبة عشوائية منها.",
        (
            ("/random pick", "يختار لعبة عشوائية من القائمة."),
            ("/random add game:<name>", "يضيف لعبة للقائمة."),
            ("/random list page:<n>", "يعرض ألعابنا (من ستيم واللي أضفناها)."),
            ("/random remove game:<name>", "يحذف لعبة (الاسم يكمّل لك تلقائيًا)."),
        ),
        ("/random add game:Minecraft", "/random pick"),
        (
            "القائمة مشتركة لكل السيرفر.",
            "ألعاب ستيم اللي لعبناها ساعة على الأقل تدخل تلقائيًا.",
        ),
    ),
    Entry(
        "steam", "🔗", "games",
        "اربط حسابك في ستيم، وشوف ملخص اللعب.",
        (
            ("/steam link profile:<link>", "يربط صفحتك في ستيم."),
            ("/steam week", "وش لعبنا من آخر ملخص."),
            ("/steam unlink", "يحذف الربط."),
        ),
        ("/steam link profile:https://steamcommunity.com/id/yourname",),
        (
            "خلِّ Game details في خصوصية ستيم Public.",
            "الملخص ينزل تلقائيًا كل جمعة من الساعة 3 العصر.",
        ),
    ),
    Entry(
        "library", "📚", "games",
        "أكثر ألعابنا لعبًا في ستيم.",
        (
            ("/library", "للكل."),
            ("/library member:<name>", "لعضو واحد."),
        ),
        ("/library",),
    ),
    Entry(
        "common", "🤝", "games",
        "الألعاب اللي يملكها كل من ربط حسابه.",
        (("/common", "يحتاج حسابين مربوطين على الأقل."),),
        ("/common",),
    ),
    Entry(
        "backlog", "🕹️", "games",
        "ألعاب نبي نجربها مع تصويت، والأكثر أصواتًا يطلع فوق.",
        (
            ("/backlog add game:<name>", "يضيف لعبة نبي نجربها."),
            ("/backlog vote game:<name>", "تصوّت للعبة، أو تسحب صوتك لو صوّتّ قبل."),
            ("/backlog list", "يعرض الألعاب مرتبة بعدد الأصوات."),
            ("/backlog remove game:<name>", "يحذف لعبة."),
        ),
        ("/backlog add game:Valorant", "/backlog vote game:Valorant"),
        (
            "لما تضيف لعبة يُحسب صوتك تلقائيًا.",
            "الحذف لمن أضاف اللعبة أو للمشرف فقط.",
        ),
    ),
    Entry(
        "teams", "👥", "games",
        "يقسّم الربع لفرق عشوائية.",
        (
            ("/teams", "يقسّم اللي في الروم الصوتي لفريقين."),
            ("/teams teams:<2-4>", "يغيّر عدد الفرق."),
            ("/teams names:<a, b, c>", "يقسّم أسماء تكتبها بنفسك (بينها فاصلة)."),
        ),
        ("/teams", "/teams teams:3", "/teams names:Ali, Sara, Omar, Huda"),
        (
            "إذا ما كتبت الأسماء لازم تكون داخل روم صوتي.",
            "البوتات ما تدخل في التقسيم.",
        ),
    ),
    Entry(
        "poll", "📊", "games",
        "تصويت سريع بأزرار.",
        (("/poll question:<text> options:<a, b, c>", "من 2 إلى 5 خيارات بينها فاصلة."),),
        ("/poll question:What do we play? options:Rocket League, Minecraft, Valorant",),
        (
            "صوت واحد لكل شخص، وتقدر تغيّر صوتك.",
            "النتائج تظهر بالأعداد والنسب.",
            "الأزرار تبقى شغّالة حتى بعد إعادة تشغيل البوت.",
        ),
    ),
    Entry(
        "remind", "⏰", "time",
        "تذكير يوصلك في نفس القناة.",
        (("/remind when:<time> text:<what>", "يذكّرك بالوقت المحدد، ومعه منشن لك."),),
        (
            "/remind when:30m text:call Ahmed",
            "/remind when:1h30m text:check the build",
            "/remind when:9pm text:match night",
        ),
        (
            "بعد نصف ساعة: `30m`",
            "بعد ساعتين: `2h`",
            "بعد يوم: `1d`",
            "الساعة التاسعة مساءً: `9pm` أو `21:00`",
            "الوقت بتوقيت البحرين.",
            "إذا كان البوت طافي وقت التذكير، يوصلك أول ما يشتغل مع تنبيه أنه متأخر.",
        ),
    ),
    Entry(
        "focus", "🎯", "time",
        "مؤقت تركيز للشغل أو البرمجة.",
        (
            ("/focus start minutes:<n> goal:<text>", "يبدأ جلسة وينبّهك لما تخلص (الهدف اختياري)."),
            ("/focus stop", "يلغي جلستك."),
        ),
        ("/focus start", "/focus start minutes:50 goal:finish the bot"),
        (
            "الافتراضي 25 دقيقة، والحد الأقصى 180.",
            "جلسة واحدة لكل شخص في نفس الوقت.",
            "تبقى الجلسة حتى بعد إعادة تشغيل البوت.",
        ),
    ),
    Entry(
        "project", "📁", "work",
        "مشاريعنا، وكل مشروع مربوط بمستودع في جيت هب.",
        (
            ("/project add name:<name> repo:<owner/name> description:<text>", "يسجّل مشروعًا (الوصف اختياري)."),
            ("/project list", "يعرض المشاريع وروابط مستودعاتها."),
            ("/project remove name:<name>", "يحذف المشروع من القائمة."),
        ),
        ("/project add name:Bot repo:WaleedSaleh2/my-discord-server",),
        (
            "يقبل أيضًا رابط المستودع الكامل.",
            "حذف المشروع ما يمس المستودع في جيت هب.",
            "لازم يكون المستودع ضمن صلاحيات توكن البوت.",
            "الحذف لمن سجّل المشروع أو للمشرف فقط.",
        ),
    ),
    Entry(
        "issue", "🐛", "work",
        "مهام المشروع في جيت هب من دسكورد.",
        (
            ("/issue create project:<name> title:<text> body:<text>", "ينشئ مهمة جديدة (التفاصيل اختيارية)."),
            ("/issue list project:<name>", "يعرض المهام المفتوحة."),
            ("/issue close project:<name> number:<n>", "يقفل مهمة."),
        ),
        ("/issue create project:Bot title:add polls", "/issue list project:Bot", "/issue close project:Bot number:3"),
        (
            "سجّل المشروع أولًا بالأمر `/project`.",
            "المهمة تظهر في جيت هب، وفي آخرها اسم من أنشأها من دسكورد.",
            "إشعاراتها تظهر في القناة المخصصة لجيت هب.",
        ),
    ),
    Entry(
        "tasks", "📋", "work",
        "قائمة مهام خفيفة لكل مشروع، داخل دسكورد فقط.",
        (
            ("/tasks add project:<name> text:<what>", "يضيف مهمة."),
            ("/tasks list project:<name> show_done:<true>", "يعرض المهام المفتوحة (الخيارات اختيارية)."),
            ("/tasks done task_id:<n>", "يعلّم المهمة منجزة."),
            ("/tasks remove task_id:<n>", "يحذف المهمة."),
        ),
        ("/tasks add project:Bot text:add reminders", "/tasks done task_id:1"),
        (
            "رقم المهمة يظهر بجانبها مثل #3.",
            "لمهام الكود الحقيقية استخدم الأمر `/issue`.",
        ),
    ),
    Entry(
        "note", "📝", "work",
        "ملاحظات وروابط نحفظها ونبحث فيها كلنا.",
        (
            ("/note add text:<text> tag:<label>", "يحفظ ملاحظة أو رابطًا (الوسم اختياري)."),
            ("/note list tag:<label>", "يعرض آخر الملاحظات."),
            ("/note search query:<words>", "يبحث في الملاحظات والوسوم."),
            ("/note remove note_id:<n>", "يحذف ملاحظة."),
        ),
        ("/note add text:https://docs.python.org tag:python", "/note search query:python"),
        ("الحذف لمن حفظ الملاحظة أو للمشرف فقط.",),
    ),
    Entry(
        "invite", "✉️", "other",
        "للمشرف: دعوة لمرة وحدة تعطي صاحبها أدواره أول ما يدخل.",
        (
            (
                "/invite create for_whom:<name> devs:<yes/no> gamers:<yes/no> days:<1-7>",
                "يسوي رابط دعوة لشخص، ويعطيه الأدوار تلقائيًا ويرحّب فيه.",
            ),
            ("/invite list", "يعرض الدعوات اللي ما انستخدمت بعد."),
            ("/invite preview", "يعرض لك رسالة الترحيب كما يشوفها العضو الجديد."),
        ),
        ("/invite create for_whom:Ahmed devs:True",),
        (
            "الرابط يشتغل مرة وحدة فقط، وينتهي بعد المدة اللي تحددها.",
            "الدور Crew يُعطى دائمًا، والدورين Gamers وDevs اختياريين.",
            "إذا ما عرف البوت أي دعوة انستخدمت، ما يعطي أدوارًا ويرسل لك رسالة خاصة.",
            "الرابط والأمر يظهران لك وحدك.",
        ),
    ),
    Entry(
        "ping", "🏓", "other",
        "يتأكد إن البوت شغّال.",
        (("/ping", "يرد Pong مع سرعة الاتصال بالميلي ثانية."),),
    ),
    Entry(
        "help", "📖", "other",
        "يعرض هذا الدليل.",
        (
            ("/help", "يعرض كل الأوامر."),
            ("/help command:<name>", "يعرض تفاصيل أمر معيّن."),
        ),
        ("/help", "/help command:remind"),
    ),
)

BY_NAME = {entry.name: entry for entry in GUIDE}


def missing_from_guide(command_names):
    """Return (commands with no entry, entries with no command)."""
    names = set(command_names)
    return sorted(names - BY_NAME.keys()), sorted(BY_NAME.keys() - names)


def overview_embeds():
    """Every command, one line each, one embed per category."""
    embeds = []
    for index, (key, (title, colour)) in enumerate(CATEGORIES.items()):
        embed = discord.Embed(title=title, colour=colour)
        if index == 0:
            embed.description = f"{INTRO}\n\n{DETAIL_HINT}"
        for entry in (e for e in GUIDE if e.category == key):
            embed.add_field(name=f"{entry.icon} /{entry.name}", value=entry.summary, inline=False)
        if index == len(CATEGORIES) - 1:
            embed.set_footer(text=FOOTER)
        embeds.append(embed)
    return embeds


def detail_embed(entry):
    """One command in full."""
    _title, colour = CATEGORIES[entry.category]
    embed = discord.Embed(
        title=f"{entry.icon} /{entry.name}", description=entry.summary, colour=colour
    )
    usage = "\n".join(f"`{syntax}`\n↳ {what}" for syntax, what in entry.usage)
    embed.add_field(name="طريقة الاستخدام", value=usage, inline=False)
    if entry.examples:
        embed.add_field(
            name="أمثلة",
            value="\n".join(f"`{e}`" for e in entry.examples),
            inline=False,
        )
    if entry.notes:
        embed.add_field(
            name="ملاحظات",
            value="\n".join(f"• {n}" for n in entry.notes),
            inline=False,
        )
    embed.set_footer(text=FOOTER)
    return embed


def as_text():
    """The overview as plain Discord text, for a pinned message."""
    parts = [f"📖 **دليل أوامر البوت**\n{INTRO}\n{DETAIL_HINT}"]
    for key, (title, _colour) in CATEGORIES.items():
        block = [f"**{title}**"]
        for entry in (e for e in GUIDE if e.category == key):
            block.append(f"{entry.icon} **/{entry.name}**\n{entry.summary}")
        parts.append("\n".join(block))
    parts.append(FOOTER)
    return "\n\n".join(parts)


class Help(commands.Cog):
    def __init__(self, bot):
        self.bot = bot

    @app_commands.command(name="help", description="Show all bot commands, or one command in detail")
    @app_commands.describe(
        command="Pick a command to see it in detail",
        public="Moderators only: post the guide in this channel for everyone (then pin it)",
    )
    @app_commands.choices(
        command=[app_commands.Choice(name=f"/{e.name}", value=e.name) for e in GUIDE]
    )
    @app_commands.guild_only()
    async def help(
        self,
        interaction: discord.Interaction,
        command: str | None = None,
        public: bool = False,
    ):
        if public and not interaction.user.guild_permissions.manage_messages:
            await interaction.response.send_message(
                "Only a moderator can post the guide for everyone.", ephemeral=True
            )
            return
        if command and command in BY_NAME:
            embeds = [detail_embed(BY_NAME[command])]
        else:
            embeds = overview_embeds()
        await interaction.response.send_message(embeds=embeds, ephemeral=not public)


async def setup(bot):
    await bot.add_cog(Help(bot))
