"""A small Steam Web API client for /steam, /library, /common and /random.

The key comes from STEAM_API_KEY in .env. Steam wants it in the URL, so errors
are replaced with fixed texts: a URL must never reach a message or a log.
Only public profile data is read. Games borrowed through Steam Families are not
listed as owned; a family's library is the union of what each member owns.
"""

import asyncio
import re
import time

import aiohttp

CACHE_SECONDS = 900
PROFILE_RE = re.compile(
    r"^(?:https?://)?(?:www\.)?steamcommunity\.com/(id|profiles)/([^/?#]+)", re.IGNORECASE
)
ID_RE = re.compile(r"^7656119\d{10}$")  # a 17 digit SteamID64
VANITY_RE = re.compile(r"^[A-Za-z0-9_-]{2,32}$")


class SteamError(Exception):
    """The message is safe to show to the members."""


def parse_profile(text):
    """A profile link, SteamID64 or custom name -> ('id', n), ('vanity', s) or None."""
    text = text.strip().strip("<>")
    match = PROFILE_RE.match(text)
    if match:
        kind, value = match.group(1).lower(), match.group(2)
        if kind == "profiles":
            return ("id", value) if ID_RE.match(value) else None
        return ("vanity", value) if VANITY_RE.match(value) else None
    if ID_RE.match(text):
        return ("id", text)
    return ("vanity", text) if VANITY_RE.match(text) else None


class Steam:
    base_url = "https://api.steampowered.com"

    def __init__(self, key):
        self._key = (key or "").strip().strip("\"'")
        self._session = None
        self._cache = {}  # steam_id -> (time, games)

    @property
    def configured(self):
        return bool(self._key)

    async def start(self):
        self._session = aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20))

    async def close(self):
        if self._session is not None:
            await self._session.close()

    async def _get(self, path, **params):
        if not self.configured:
            raise SteamError("ستيم غير مفعّل: STEAM_API_KEY ناقص.")
        try:
            async with self._session.get(
                self.base_url + path, params={"key": self._key, **params}
            ) as resp:
                if resp.status == 200:
                    return (await resp.json()).get("response", {})
                status = resp.status
        except (aiohttp.ClientError, asyncio.TimeoutError, ValueError):
            raise SteamError("ما قدرت أوصل لستيم. جرّب بعد دقيقة.") from None
        if status in (401, 403):
            raise SteamError("ستيم رفض المفتاح. يحتاج صاحب السيرفر يتأكد منه.")
        raise SteamError(f"ستيم رد بخطأ ({status}). جرّب بعد شوي.")

    async def resolve(self, text):
        """Return (steam_id, persona name) for what the member typed."""
        parsed = parse_profile(text)
        if parsed is None:
            raise SteamError("ما فهمت الرابط. انسخ رابط صفحتك في ستيم كامل.")
        kind, value = parsed
        if kind == "vanity":
            found = await self._get("/ISteamUser/ResolveVanityURL/v1/", vanityurl=value)
            if found.get("success") != 1:
                raise SteamError("ما لقيت حساب بهذا الرابط.")
            value = found["steamid"]
        data = await self._get("/ISteamUser/GetPlayerSummaries/v2/", steamids=value)
        players = data.get("players") or []
        if not players:
            raise SteamError("ما لقيت حساب بهذا الرابط.")
        return value, players[0].get("personaname", value)

    async def games(self, steam_id, *, fresh=False):
        """{appid: {name, minutes, two_weeks, owned}} for one member.

        Owned games, plus recently played ones that are not owned (borrowed).
        """
        cached = self._cache.get(steam_id)
        if cached and not fresh and time.monotonic() - cached[0] < CACHE_SECONDS:
            return cached[1]
        owned = await self._get(
            "/IPlayerService/GetOwnedGames/v1/",
            steamid=steam_id, include_appinfo=1, include_played_free_games=1,
        )
        if "games" not in owned and owned.get("game_count") != 0:
            raise SteamError(
                "ما أقدر أشوف ألعابك. خلِّ Game details في إعدادات الخصوصية Public."
            )
        recent = await self._get("/IPlayerService/GetRecentlyPlayedGames/v1/", steamid=steam_id)
        games = {}
        for is_owned, rows in ((True, owned.get("games", [])), (False, recent.get("games", []))):
            for row in rows:
                if row["appid"] in games or not row.get("name"):
                    continue
                games[row["appid"]] = {
                    "name": row["name"],
                    "minutes": row.get("playtime_forever", 0),
                    "two_weeks": row.get("playtime_2weeks", 0),
                    "owned": is_owned,
                }
        # playtime_2weeks comes with the recent list; copy it onto owned games.
        for row in recent.get("games", []):
            if row["appid"] in games:
                games[row["appid"]]["two_weeks"] = row.get("playtime_2weeks", 0)
        self._cache[steam_id] = (time.monotonic(), games)
        return games
