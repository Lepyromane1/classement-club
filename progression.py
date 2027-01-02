"""Classement des gains de trophées du jour (base de départ = 1er passage après minuit, heure de Paris)."""
import asyncio
import json
import os
import sys
from datetime import datetime, timezone
from zoneinfo import ZoneInfo
from urllib.parse import quote
import aiohttp

DISCORD = "https://discord.com/api/v10"
BASELINE_FILE = "baseline.json"
TZ = ZoneInfo("Europe/Paris")
TITLE = "📈 Progression du jour"
MEDALS = {1: "🥇", 2: "🥈", 3: "🥉"}


def ranking(base_players, current):
    """[(nom, gain, trophées)] trié par gain décroissant."""
    rows = []
    for tag, cur in current.items():
        start = base_players.get(tag, cur)["trophies"]
        rows.append((cur["name"], cur["trophies"] - start, cur["trophies"]))
    rows.sort(key=lambda r: (-r[1], -r[2]))
    return rows


def update_baseline(baseline, members, today):
    current = {m["tag"]: {"name": m["name"], "trophies": m["trophies"]} for m in members}
    if not baseline or baseline.get("date") != today:
        yesterday = baseline.get("yesterday") if baseline else None
        if baseline and baseline.get("players"):
            top = [r for r in ranking(baseline["players"], current)[:3] if r[1] > 0]
            yesterday = {"date": baseline["date"], "top": [[n, g] for n, g, _ in top]}
        return {"date": today, "players": current, "yesterday": yesterday}
    new = dict(baseline)
    players = dict(baseline["players"])
    for tag, cur in current.items():
        if tag not in players:  # nouveau joueur : compte à partir de maintenant
            players[tag] = cur
    new["players"] = players
    return new


def fmt_gain(g):
    return "±0" if g == 0 else f"{g:+d}"


def build_embed(baseline, members):
    current = {m["tag"]: {"name": m["name"], "trophies": m["trophies"]} for m in members}
    rows = ranking(baseline["players"], current)
    lines = []
    for i, (name, gain, trophies) in enumerate(rows, start=1):
        rank = MEDALS.get(i, f"`{i:>2}.`") if gain > 0 or i > 3 else f"`{i:>2}.`"
        t = f"{trophies:,}".replace(",", " ")
        lines.append(f"{rank} **{name}** — {fmt_gain(gain)} (🏆 {t})")
    embed = {
        "title": TITLE,
        "description": "\n".join(lines)[:4000],
        "color": 0x2ECC71,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "footer": {"text": "Gains depuis minuit (heure de Paris)"},
    }
    y = baseline.get("yesterday")
    if y and y.get("top"):
        d = datetime.strptime(y["date"], "%Y-%m-%d").strftime("%d/%m")
        embed["fields"] = [{
            "name": f"🏆 Meilleurs du {d}",
            "value": "\n".join(f"{MEDALS[i]} **{n}** {fmt_gain(g)}" for i, (n, g) in enumerate(y["top"], 1)),
        }]
    return embed


async def main():
    token = os.environ["DISCORD_TOKEN"].strip().strip('"').removeprefix("Bot ").strip()
    brawl_key = os.environ["BRAWL_API_KEY"].strip().strip('"')
    club_tag = os.environ["CLUB_TAG"].strip().upper().replace("#", "")
    channel_id = os.environ["PROGRESS_CHANNEL_ID"].strip()
    api = os.getenv("API_BASE") or "https://api.brawlstars.com/v1"
    headers = {"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (club-progress, 1.0)"}

    async with aiohttp.ClientSession() as session:
        async with session.get(
            f"{api}/clubs/%23{club_tag}", headers={"Authorization": f"Bearer {brawl_key}"}
        ) as r:
            if r.status != 200:
                sys.exit(f"[API] {r.status}: {await r.text()}")
            members = (await r.json())["members"]

        sem = asyncio.Semaphore(5)

        async def fresh(m):
            async with sem:
                async with session.get(
                    f"{api}/players/{quote(m['tag'], safe='')}",
                    headers={"Authorization": f"Bearer {brawl_key}"},
                ) as rp:
                    if rp.status == 200:
                        m["trophies"] = (await rp.json())["trophies"]

        await asyncio.gather(*(fresh(m) for m in members))

        baseline = None
        if os.path.exists(BASELINE_FILE):
            with open(BASELINE_FILE, encoding="utf-8") as f:
                baseline = json.load(f)
        today = datetime.now(TZ).strftime("%Y-%m-%d")
        new_baseline = update_baseline(baseline, members, today)
        if new_baseline != baseline:
            with open(BASELINE_FILE, "w", encoding="utf-8") as f:
                json.dump(new_baseline, f, ensure_ascii=False, indent=1)

        embed = build_embed(new_baseline, members)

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
            print("Progression mise à jour.")
        else:
            await discord("POST", f"/channels/{channel_id}/messages", json={"embeds": [embed]})
            print("Progression postée.")


if __name__ == "__main__":
    asyncio.run(main())
