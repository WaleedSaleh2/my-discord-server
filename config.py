"""Server layout: roles, categories and channels.

Edit this file to change what setup_server.py builds. The layout follows
section 2 and section 3 of PLAN.md.
"""

from dataclasses import dataclass, field


@dataclass(frozen=True)
class RoleSpec:
    name: str
    # Permissions the role itself carries (server-wide). Everything else a
    # member can do comes from the default @everyone permissions.
    permissions: dict = field(default_factory=dict)
    mentionable: bool = False
    hoist: bool = False


@dataclass(frozen=True)
class ChannelSpec:
    name: str
    kind: str  # "text", "forum" or "voice"
    topic: str = ""
    read_only: bool = False  # Crew can read but not post
    bot_post: bool = False  # a ready-made bot posts here (Bots role)


@dataclass(frozen=True)
class CategorySpec:
    name: str
    channels: tuple
    # The member role that can see this category. Crew sees everything except
    # the categories that name another role here.
    access_role: str = "Crew"


# "Owner" is not a role: it comes with owning the server.
CREW_ROLE = "Crew"
GAMERS_ROLE = "Gamers"
DEVS_ROLE = "Devs"
BOTS_ROLE = "Bots"

ROLES = (
    # Crew: everything below is on top of what @everyone already has.
    # Seeing channels is granted per channel, so a leaked invite sees nothing.
    RoleSpec(
        CREW_ROLE,
        permissions={"create_expressions": True, "create_events": True},
        hoist=True,
    ),
    # Gamers: no extra permissions; exists to be mentioned by /play.
    RoleSpec(GAMERS_ROLE, mentionable=True),
    # Devs: the members who work on the projects. Only Devs see DEV AND WORK.
    RoleSpec(DEVS_ROLE),
    # Bots: ready-made bots; per-channel access is set on their channels.
    RoleSpec(BOTS_ROLE),
)

CATEGORIES = (
    CategorySpec(
        "HOME",
        (
            ChannelSpec("general", "text", "Daily chat"),
            ChannelSpec("clips", "text", "Clips and highlights"),
            ChannelSpec("plans", "text", "When and what we play. Use /play here"),
        ),
    ),
    CategorySpec(
        "GAMING",
        (
            ChannelSpec("game-chat", "text", "Game talk, settings, builds"),
            ChannelSpec(
                "game-updates", "text", "Game news and patch notes from MonitoRSS",
                read_only=True, bot_post=True,
            ),
            ChannelSpec(
                "free-games", "text", "Free game alerts from FreeStuff",
                read_only=True, bot_post=True,
            ),
        ),
    ),
    CategorySpec(
        "DEV AND WORK",
        access_role=DEVS_ROLE,
        channels=(
            ChannelSpec("dev-chat", "text", "Code questions and tools"),
            ChannelSpec("projects", "forum", "One post per project"),
            ChannelSpec(
                "tech-news", "text", "RSS feeds from MonitoRSS",
                read_only=True, bot_post=True,
            ),
            ChannelSpec(
                "ai-news", "text", "AI news from MonitoRSS",
                read_only=True, bot_post=True,
            ),
            # GitHub posts through a webhook, which needs no role.
            ChannelSpec(
                "github", "text", "Repository activity by webhook",
                read_only=True,
            ),
            ChannelSpec("work", "text", "Opportunities, files, ideas"),
        ),
    ),
    CategorySpec(
        "VOICE",
        (
            ChannelSpec("Gaming", "voice"),
            ChannelSpec("Chill", "voice"),
            ChannelSpec("Focus", "voice"),
            # The AFK channel and timeout are set by hand in Server Settings.
            ChannelSpec("AFK", "voice"),
        ),
    ),
)
