"""Build the server layout from config.py.

Safe to run twice: it creates what is missing and never deletes anything.

Usage:
    python setup_server.py --dry-run                  test server, print only
    python setup_server.py                            test server, apply
    python setup_server.py --target main --dry-run    main server, print only
    python setup_server.py --target main --yes        main server, apply
"""

import argparse
import os
import sys
import traceback

import discord
from dotenv import load_dotenv

import config

# Permissions the bot needs to run this script (section 5 of PLAN.md).
# create_expressions and create_events are needed only to give them to Crew.
BOT_NEEDS = (
    "manage_channels",
    "manage_roles",
    "view_channel",
    "send_messages",
    "embed_links",
    "read_message_history",
    "mention_everyone",
    "connect",
    "speak",
    "stream",
)

CHANNEL_CLASS = {
    "text": discord.TextChannel,
    "forum": discord.ForumChannel,
    "voice": discord.VoiceChannel,
}


class Report:
    """Collects what changed (or would change) and what needs attention."""

    def __init__(self, dry_run):
        self.dry_run = dry_run
        self.changes = 0
        self.warnings = 0

    def change(self, message):
        self.changes += 1
        print(f"  {'[would] ' if self.dry_run else ''}{message}")

    def warn(self, message):
        self.warnings += 1
        print(f"  [warning] {message}")


def find_by_name(items, name):
    return discord.utils.find(lambda i: i.name.lower() == name.lower(), items)


def find_channel(guild, name, kind):
    cls = CHANNEL_CLASS[kind]
    return discord.utils.find(
        lambda c: isinstance(c, cls) and c.name.lower() == name.lower(),
        guild.channels,
    )


async def ensure_role(guild, spec, report):
    me = guild.me
    my_perms = me.guild_permissions
    wanted = {k: v for k, v in spec.permissions.items() if v}

    # A bot can only grant permissions it has itself.
    missing = [k for k in wanted if not getattr(my_perms, k)]
    for k in missing:
        report.warn(
            f"bot lacks '{k}', so role {spec.name} will not get it "
            "(add it to the bot invite, or set it by hand)"
        )
        del wanted[k]
    wanted_perms = discord.Permissions(**wanted)

    role = find_by_name(guild.roles, spec.name)
    if role is None:
        report.change(f"create role {spec.name}")
        if not report.dry_run:
            role = await guild.create_role(
                name=spec.name,
                permissions=wanted_perms,
                mentionable=spec.mentionable,
                hoist=spec.hoist,
                reason="setup_server.py",
            )
        return role

    # Role comparison follows Discord's hierarchy (position, then age).
    if role >= me.top_role:
        report.warn(
            f"role {spec.name} is not below the bot's role; "
            "move the bot's role above it in Server Settings > Roles"
        )
        return role

    if not role.permissions.is_superset(wanted_perms):
        merged = discord.Permissions(role.permissions.value | wanted_perms.value)
        report.change(f"add permissions to role {spec.name}")
        if not report.dry_run:
            await role.edit(permissions=merged, reason="setup_server.py")
    return role


def overwrite_plan(roles, me, spec=None, kind="category", access=config.CREW_ROLE):
    """Return [(target, label, wanted_permissions)] for one channel.

    `access` is the member role that sees the channel. When it is not Crew,
    Crew is explicitly hidden (a member who also has the access role still
    sees it, because an allow from any of their roles wins over a deny).

    Order matters: the bot is set first so it never loses sight of the
    channel while @everyone is being hidden.
    """
    crew = roles[config.CREW_ROLE]
    member = roles[access]
    bots = roles[config.BOTS_ROLE]
    everyone = roles["@everyone"]

    member_perms = {"view_channel": True}
    if kind == "voice":
        member_perms.update(connect=True, speak=True, stream=True)
    if spec is not None and spec.read_only:
        member_perms.update(
            send_messages=False,
            send_messages_in_threads=False,
            create_public_threads=False,
            create_private_threads=False,
        )

    plan = [
        (me, "ServerBot", {"view_channel": True}),
        (member, access, member_perms),
    ]
    if access != config.CREW_ROLE:
        plan.append((crew, config.CREW_ROLE, {"view_channel": False}))
    if spec is not None and spec.bot_post:
        plan.append((
            bots,
            config.BOTS_ROLE,
            {"view_channel": True, "send_messages": True, "embed_links": True},
        ))
    plan.append((everyone, "@everyone", {"view_channel": False}))
    return plan


async def ensure_overwrites(channel, plan, report, label):
    for target, target_label, wanted in plan:
        if target is None:
            # The role does not exist yet (dry run only).
            report.change(f"set {target_label} permissions on {label}")
            continue
        current = channel.overwrites_for(target)
        diff = {k: v for k, v in wanted.items() if getattr(current, k) != v}
        if not diff:
            continue
        report.change(f"set {target_label} permissions on {label}")
        if not report.dry_run:
            current.update(**diff)
            await channel.set_permissions(
                target, overwrite=current, reason="setup_server.py"
            )


def creation_overwrites(plan):
    return {
        target: discord.PermissionOverwrite(**wanted)
        for target, _label, wanted in plan
        if target is not None
    }


async def ensure_category(guild, spec, roles, report):
    plan = overwrite_plan(roles, guild.me, access=spec.access_role)
    category = find_by_name(guild.categories, spec.name)
    if category is None:
        report.change(f"create category {spec.name}")
        if not report.dry_run:
            category = await guild.create_category(
                spec.name,
                overwrites=creation_overwrites(plan),
                reason="setup_server.py",
            )
        return category
    await ensure_overwrites(category, plan, report, f"category {spec.name}")
    return category


async def ensure_channel(guild, category, cat_name, spec, roles, report, access):
    plan = overwrite_plan(roles, guild.me, spec, spec.kind, access)
    label = f"#{spec.name}" if spec.kind != "voice" else f"voice {spec.name}"
    channel = find_channel(guild, spec.name, spec.kind)

    if channel is None:
        report.change(f"create {spec.kind} channel {spec.name} in {cat_name}")
        if report.dry_run:
            return
        kwargs = {
            "category": category,
            "overwrites": creation_overwrites(plan),
            "reason": "setup_server.py",
        }
        try:
            if spec.kind == "text":
                await guild.create_text_channel(spec.name, topic=spec.topic or None, **kwargs)
            elif spec.kind == "forum":
                await guild.create_forum(spec.name, topic=spec.topic or None, **kwargs)
            else:
                await guild.create_voice_channel(spec.name, **kwargs)
        except discord.HTTPException as e:
            report.warn(
                f"could not create {spec.kind} channel {spec.name}: {e.text}. "
                "For a forum, enable Community in Server Settings and run again"
            )
        return

    # Existing channel: move it if it sits in the wrong category, then fix
    # its permissions. Nothing is ever deleted.
    if category is None or channel.category_id != category.id:
        report.change(f"move {label} into category {cat_name}")
        if not report.dry_run:
            await channel.edit(category=category, reason="setup_server.py")
    await ensure_overwrites(channel, plan, report, label)


async def build(guild, dry_run):
    report = Report(dry_run)
    me = guild.me
    mode = "DRY RUN (nothing will be changed)" if dry_run else "APPLY"
    print(f"Server: {guild.name}  |  {mode}")

    for perm in BOT_NEEDS:
        if not getattr(me.guild_permissions, perm):
            report.warn(f"bot is missing permission '{perm}'")

    print("Roles")
    roles = {"@everyone": guild.default_role}
    for spec in config.ROLES:
        roles[spec.name] = await ensure_role(guild, spec, report)

    print("Categories and channels")
    for cat_spec in config.CATEGORIES:
        category = await ensure_category(guild, cat_spec, roles, report)
        for ch_spec in cat_spec.channels:
            await ensure_channel(
                guild, category, cat_spec.name, ch_spec, roles, report,
                cat_spec.access_role,
            )

    print()
    if report.changes == 0:
        print("No changes needed.")
    else:
        verb = "would be made" if dry_run else "made"
        print(f"{report.changes} change(s) {verb}.")
    if report.warnings:
        print(f"{report.warnings} warning(s) above need attention.")
    print("Reminder: set the AFK channel and timeout by hand in Server Settings.")
    return report


class Builder(discord.Client):
    def __init__(self, guild_id, dry_run):
        super().__init__(intents=discord.Intents.default())
        self.guild_id = guild_id
        self.dry_run = dry_run
        self.exit_code = 0

    async def on_ready(self):
        try:
            guild = self.get_guild(self.guild_id)
            if guild is None:
                print("The bot is not a member of that server. Invite it first.")
                self.exit_code = 1
                return
            await build(guild, self.dry_run)
        except discord.Forbidden as e:
            print(f"Missing Permissions: {e.text}")
            print("Compare the permission being set with the list in section 5 of PLAN.md.")
            self.exit_code = 1
        except Exception:
            traceback.print_exc()
            self.exit_code = 1
        finally:
            await self.close()


def main():
    parser = argparse.ArgumentParser(description="Build the Discord server layout.")
    parser.add_argument("--target", choices=("test", "main"), default="test",
                        help="which server to build (default: test)")
    parser.add_argument("--dry-run", action="store_true",
                        help="print the changes without making them")
    parser.add_argument("--yes", action="store_true",
                        help="required to apply changes to the main server")
    args = parser.parse_args()

    if args.target == "main" and not args.dry_run and not args.yes:
        sys.exit("Refusing to change the main server without --yes. "
                 "Run with --dry-run first.")

    load_dotenv()
    token = os.getenv("DISCORD_TOKEN")
    guild_var = "TEST_GUILD_ID" if args.target == "test" else "MAIN_GUILD_ID"
    guild_id = os.getenv(guild_var)
    if not token:
        sys.exit("DISCORD_TOKEN is empty. Put it in .env.")
    if not guild_id or not guild_id.strip().isdigit():
        sys.exit(f"{guild_var} is empty or not a number. Put it in .env.")

    client = Builder(int(guild_id), args.dry_run)
    try:
        # Strip spaces and quotes that are easy to paste by mistake.
        client.run(token.strip().strip("\"'"), log_handler=None)
    except discord.LoginFailure:
        sys.exit(
            "Discord rejected the token. Check DISCORD_TOKEN in .env: no spaces, "
            "no quotes, and it must be the Bot token (Developer Portal > Bot > "
            "Reset Token), not the Client Secret or the Application ID."
        )
    sys.exit(client.exit_code)


if __name__ == "__main__":
    main()
