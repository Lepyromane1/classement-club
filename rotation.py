"""Affiche la rotation des événements Brawl Stars dans un salon Discord."""
import asyncio
import os
import re
import sys
from datetime import datetime, timezone

import aiohttp

DISCORD = "https://discord.com/api/v10"
TITLE = "🗓️ Rotation des événements"

MODES = {
    "gemGrab": "Razzia de gemmes",
    "brawlBall": "Brawlball",
    "heist": "Braquage",
    "bounty": "Chasse à l'étoile",
    "hotZone": "Zone réservée",
    "knockout": "Hors-jeu",
    "soloShowdown": "Survivant (solo)",
    "duoShowdown": "Survivant (duo)",
    "showdown": "Survivant",
}


def parse_time(s):
    return datetime.strptime(s, "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)


def mode_label(mode):
    if mode in MODES:
        return MODES[mode]
    # "basketBrawl" -> "Basket Brawl" (nom anglais si inconnu)
    return re.sub(r"(?<!^)(?=[A-Z])", " ", mode or "?").capitalize()


def event_line(item):
    ev = item.get("event", {})
    line = f"**{mode_label(ev.get('mode'))}** — {ev.get('map') or '?'}"
    mods = ev.get("modifiers") or []
    if mods:
        line += f" · ✨ {', '.join(str(m) for m in mods)}"
    end = int(parse_time(item["endTime"]).timestamp())
    return f"{line}\n⏳ fin <t:{end}:R>"


def build_embed(events, now):
    current = [e for e in events if parse_time(e["startTime"]) <= now]
    upcoming = [e for e in events if parse_time(e["startTime"]) > now]
    current.sort(key=lambda e: e.get("slotId", 0))
    upcoming.sort(key=lambda e: parse_time(e["startTime"]))

    embed = {
        "title": TITLE,
        "color": 0x9B59B6,
        "timestamp": now.isoformat(),
        "footer": {"text": "Mise à jour automatique"},
    }
    embed["description"] = (
        "\n\n".join(event_line(e) for e in current)[:4000] if current else "Aucun événement en cours."
    )
    if upcoming:
        text = "\n\n".join(
            f"{event_line(e)}".replace("⏳ fin", "⏳ fin") for e in upcoming
        )
        embed["fields"] = [{"name": "🔜 À venir", "value": text[:1000]}]
    return embed


async def main():
    token = os.environ["DISCORD_TOKEN"].strip().strip('"').removeprefix("Bot ").strip()
    brawl_key = os.environ["BRAWL_API_KEY"].strip().strip('"')
    channel_id = os.environ["EVENTS_CHANNEL_ID"].strip()
    api = os.getenv("API_BASE") or "https://api.brawlstars.com/v1"
    headers = {"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (club-events, 1.0)"}

    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{api}/events/rotation", headers={"Authorization": f"Bearer {brawl_key}"}
        ) as r:
            if r.status != 200:
                sys.exit(f"[API] {r.status}: {await r.text()}")
            data = await r.json()
        events = data.get("items", []) if isinstance(data, dict) else data

        embed = build_embed(events, datetime.now(timezone.utc))

        async def discord(method, path, **kw):
            async with session.request(method, DISCORD + path, headers=headers, **kw) as r:
                if r.status >= 300:
                    sys.exit(f"[Discord] {r.status} sur {path}: {await r.text()}")
                return await r.json()

        me = await discord("GET", "/users/@me")
        recent = await discord("GET", f"/channels/{channel_id}/messages", params={"limit": 50})
        mine = next(
            (m for m in recent if m["author"]["id"] == me["id"] and m.get("embeds")
             and m["embeds"][0].get("title") == TITLE),
            None,
        )
        if mine:
            await discord("PATCH", f"/channels/{channel_id}/messages/{mine['id']}", json={"embeds": [embed]})
            print("Rotation mise à jour.")
        else:
            await discord("POST", f"/channels/{channel_id}/messages", json={"embeds": [embed]})
            print("Rotation postée.")


if __name__ == "__main__":
    asyncio.run(main())