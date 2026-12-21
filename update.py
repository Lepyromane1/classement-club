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

ROLES = {"president": "👑", "vicePresident": "⭐", "senior": "🔹", "member": "▫️"}
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}
DISCORD_HEADERS = {
    "Authorization": f"Bot {DISCORD_TOKEN}",
    "User-Agent": "DiscordBot (club-ranking, 1.0)",
}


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
    inactivity = await asyncio.gather(
        *(days_inactive(session, sem, m["tag"]) for m in members)
    )
    lines = []
    for i, (m, d) in enumerate(zip(members, inactivity), start=1):
        rank = MEDALS.get(i, f"`{i:>2}.`")
        role = ROLES.get(m["role"], "▫️")
        profile = f"https://brawlify.com/stats/profile/{m['tag'].lstrip('#')}"
        trophies = f"{m['trophies']:,}".replace(",", " ")
        lines.append(f"{rank} {role} [{m['name']}]({profile}) — 🏆 **{trophies}** — {activity_label(d)}")
    club_trophies = f"{club['trophies']:,}".replace(",", " ")
    return {
        "title": f"🏅 {club['name']} — Classement",
        "description": "\n".join(lines),
        "color": 0xF1C40F,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fields": [
            {"name": "Club", "value": f"🏆 {club_trophies} trophées · 👥 {len(members)}/30"}
        ],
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


asyncio.run(main())
