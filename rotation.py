"""Affiche la rotation des événements Brawl Stars dans un salon Discord."""
import asyncio
import os
import re
import sys
from datetime import datetime, timezone

import aiohttp

DISCORD = "https://discord.com/api/v10"
TITLE = "🗓️ Rotation des événements"

# mode API : (emoji, nom français)
MODES = {
    "gemGrab": ("💎", "Razzia de gemmes"),
    "brawlBall": ("⚽", "Brawlball"),
    "heist": ("💰", "Braquage"),
    "bounty": ("⭐", "Chasse à l'étoile"),
    "hotZone": ("🔥", "Zone réservée"),
    "knockout": ("🥊", "Hors-jeu"),
    "soloShowdown": ("💀", "Survivant (solo)"),
    "duoShowdown": ("💀", "Survivant (duo)"),
    "showdown": ("💀", "Survivant"),
    "basketBrawl": ("🏀", "Basket Brawl"),
    "volleyBrawl": ("🏐", "Volley Brawl"),
    "payload": ("🚚", "Convoi"),
    "wipeout": ("⚔️", "Anéantissement"),
    "bossFight": ("👹", "Combat de boss"),
    "roboRumble": ("🤖", "Robo Rumble"),
    "bigGame": ("🐘", "Gros Brawler"),
}


def parse_time(s):
    return datetime.strptime(s, "%Y%m%dT%H%M%S.%fZ").replace(tzinfo=timezone.utc)


def mode_info(mode):
    if mode in MODES:
        return MODES[mode]
    pretty = re.sub(r"(?<!^)(?=[A-Z])", " ", mode or "?").capitalize()
    return "🎮", pretty


def event_field(item, upcoming):
    ev = item.get("event", {})
    emoji, name = mode_info(ev.get("mode"))
    lines = [f"📍 {ev.get('map') or '?'}"]
    mods = ev.get("modifiers") or []
    if mods:
        lines.append(f"✨ {', '.join(str(m) for m in mods)}")
    if upcoming:
        start = int(parse_time(item["startTime"]).timestamp())
        lines.append(f"⏳ début <t:{start}:R>")
    else:
        end = int(parse_time(item["endTime"]).timestamp())
        lines.append(f"⏳ fin <t:{end}:R>")
    return {"name": f"{emoji}  {name}", "value": "\n".join(lines) + "\n\u200b", "inline": False}


def build_embed(events, now):
    current = [e for e in events if parse_time(e["startTime"]) <= now]
    upcoming = [e for e in events if parse_time(e["startTime"]) > now]
    current.sort(key=lambda e: e.get("slotId", 0))
    upcoming.sort(key=lambda e: parse_time(e["startTime"]))

    fields = [event_field(e, False) for e in current]
    if upcoming:
        fields.append({"name": "━━━━━━━━━━━━━━━━", "value": "🔜 **À venir**\n\u200b", "inline": False})
        fields += [event_field(e, True) for e in upcoming]

    return {
        "title": TITLE,
        "description": "🟢 **En cours**\n\u200b" if current else "Aucun événement en cours.",
        "color": 0x9B59B6,
        "timestamp": now.isoformat(),
        "fields": fields[:25],
        "footer": {"text": "Mise à jour automatique"},
    }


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