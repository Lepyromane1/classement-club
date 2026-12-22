"""Met à jour le classement du club Brawl Stars dans un salon Discord.
Lancé automatiquement par GitHub Actions (aucun bot en ligne nécessaire)."""
import asyncio
import os
import sys
from datetime import datetime, timezone
from urllib.parse import quote

import aiohttp

DISCORD_TOKEN = os.environ["DISCORD_TOKEN"].strip().strip('"').removeprefix("Bot ").strip()
BRAWL_API_KEY = os.environ["BRAWL_API_KEY"].strip().strip('"')
CLUB_TAG = os.environ["CLUB_TAG"].strip().upper().replace("#", "")
CHANNEL_ID = os.environ["CHANNEL_ID"].strip()
API = os.getenv("API_BASE") or "https://api.brawlstars.com/v1"
DISCORD = "https://discord.com/api/v10"

# Pays pour le classement national des clubs (code à 2 lettres : FR, BE, CH, CA...)
COUNTRY = "FR"

ROLES = {"president": "👑", "vicePresident": "⭐", "senior": "🔹", "member": "▫️"}
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
DISCORD_HEADERS = {
    "Authorization": f"Bot {DISCORD_TOKEN}",
    "User-Agent": "DiscordBot (club-ranking, 1.0)",
}


def fmt(n):
    return f"{n:,}".replace(",", " ")


async def brawl_get(session, path):
    async with session.get(
        API + path, headers={"Authorization": f"Bearer {BRAWL_API_KEY}"}
    ) as resp:
        if resp.status == 200:
            return await resp.json()
        print(f"[API] {resp.status} sur {path}: {await resp.text()}")
        return None


def parse_time(s):
    return datetime.strptime(s, "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)


async def days_inactive(session, sem, tag):
    async with sem:
        data = await brawl_get(session, f"/players/{quote(tag, safe='')}/battlelog")
    items = (data or {}).get("items") or []
    if not items:
        return None
    newest = max(parse_time(i["battleTime"]) for i in items)
    return (datetime.now(timezone.utc) - newest).total_seconds() / 86400


def activity_label(days):
    if days is None:
        return "⚪ ?"
    if days < 1:
        return "🟢 aujourd'hui"
    d = int(days)
    if d <= 1:
        return "🟢 1 j"
    if d < 7:
        return f"🟠 {d} j"
    return f"🔴 {d} j"


async def club_rank(session, scope):
    """Position du club dans le top 200 des clubs (scope = code pays ou 'global')."""
    data = await brawl_get(session, f"/rankings/{scope}/clubs?limit=200")
    items = (data or {}).get("items") or []
    if not items:
        return None
    for i, c in enumerate(items):
        if c["tag"].lstrip("#").upper() == CLUB_TAG:
            return {
                "rank": c.get("rank", i + 1),
                "mine": c,
                "above": items[i - 1] if i > 0 else None,
                "below": items[i + 1] if i + 1 < len(items) else None,
            }
    return {"rank": None, "last": items[-1]}


def rank_text(label, res, show_missing):
    if res is None:
        return None
    if res["rank"] is None:
        if not show_missing:
            return None
        return f"{label} : hors du top 200 (le 200ᵉ a {fmt(res['last']['trophies'])} 🏆)"
    text = f"{label} : **#{res['rank']}**"
    mine = res["mine"]["trophies"]
    if res["above"]:
        text += f" · à {fmt(res['above']['trophies'] - mine)} 🏆 du #{res['rank'] - 1}"
    if res["below"]:
        text += f" · {fmt(mine - res['below']['trophies'])} 🏆 d'avance sur #{res['rank'] + 1}"
    return text


def flag(code):
    if len(code) == 2 and code.isalpha():
        return "".join(chr(0x1F1E6 + ord(c) - 65) for c in code.upper())
    return "🏳️"


async def build_embed(session):
    club = await brawl_get(session, f"/clubs/%23{CLUB_TAG}")
    if not club:
        sys.exit("Impossible de récupérer le club (clé API, IP/proxy ou tag ?)")

    sem_p = asyncio.Semaphore(5)

    async def fresh(m):
        async with sem_p:
            data = await brawl_get(session, f"/players/{quote(m['tag'], safe='')}")
        if data:
            m["trophies"] = data["trophies"]

    await asyncio.gather(*(fresh(m) for m in club["members"]))
    members = sorted(club["members"], key=lambda m: m["trophies"], reverse=True)
    sem = asyncio.Semaphore(5)
    inactivity, national, world = await asyncio.gather(
        asyncio.gather(*(days_inactive(session, sem, m["tag"]) for m in members)),
        club_rank(session, COUNTRY),
        club_rank(session, "global"),
    )

    lines = []
    for i, (m, d) in enumerate(zip(members, inactivity), start=1):
        rank = MEDALS.get(i, f"`{i:>2}.`")
        role = ROLES.get(m["role"], "▫️")
        profile = f"https://brawlify.com/stats/profile/{m['tag'].lstrip('#')}"
        lines.append(
            f"{rank} {role} [{m['name']}]({profile}) — 🏆 **{fmt(m['trophies'])}** — {activity_label(d)}"
        )

    club_lines = [f"🏆 {fmt(club['trophies'])} trophées · 👥 {len(members)}/30"]
    for text in (
        rank_text(f"{flag(COUNTRY)} {COUNTRY}", national, show_missing=True),
        rank_text("🌍 Monde", world, show_missing=False),
    ):
        if text:
            club_lines.append(text)

    return {
        "title": f"🏅 {club['name']} — Classement",
        "description": "\n".join(lines),
        "color": 0xF1C40F,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fields": [{"name": "Club", "value": "\n".join(club_lines)}],
        "footer": {"text": "Mise à jour auto · 🟢 actif  🟠 2-6 j  🔴 7 j+"},
    }


async def discord_request(session, method, path, **kwargs):
    async with session.request(method, DISCORD + path, headers=DISCORD_HEADERS, **kwargs) as resp:
        if resp.status >= 300:
            sys.exit(f"[Discord] {resp.status} sur {path}: {await resp.text()}")
        return await resp.json()


async def main():
    async with aiohttp.ClientSession() as session:
        embed = await build_embed(session)
        me = await discord_request(session, "GET", "/users/@me")
        recent = await discord_request(
            session, "GET", f"/channels/{CHANNEL_ID}/messages", params={"limit": 50}
        )
        mine = next(
            (m for m in recent if m["author"]["id"] == me["id"] and m.get("embeds")), None
        )
        if mine:
            await discord_request(
                session, "PATCH", f"/channels/{CHANNEL_ID}/messages/{mine['id']}",
                json={"embeds": [embed]},
            )
            print("Message mis à jour.")
        else:
            await discord_request(
                session, "POST", f"/channels/{CHANNEL_ID}/messages", json={"embeds": [embed]}
            )
            print("Nouveau message posté.")


if __name__ == "__main__":
    asyncio.run(main())
