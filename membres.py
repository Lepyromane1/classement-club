"""Compare les membres du serveur Discord avec les membres du club Brawl Stars.
Poste un rapport dans un salon (REPORT_CHANNEL_ID), lancé par GitHub Actions."""
import asyncio
import json
import os
import sys
import unicodedata
from datetime import datetime, timezone

import aiohttp

DISCORD = "https://discord.com/api/v10"
REPORT_TITLE = "🔎 Membres Discord / Club"


def norm(s: str) -> str:
    s = unicodedata.normalize("NFKD", s or "")
    s = "".join(c for c in s if not unicodedata.combining(c))
    return "".join(c for c in s.lower() if c.isalnum())


def names_of(member: dict) -> list:
    user = member["user"]
    candidates = [member.get("nick"), user.get("global_name"), user.get("username")]
    return [n for n in candidates if n]


def compare(discord_members, club_members, aliases):
    """Retourne les 4 listes du rapport."""
    club_by_tag = {m["tag"].upper(): m for m in club_members}
    club_norm = [(norm(m["name"]), m) for m in club_members]

    sure, probable, not_in_club = [], [], []
    matched_tags = set()

    for dm in discord_members:
        if dm["user"].get("bot"):
            continue
        names = names_of(dm)
        label = names[0]
        found = None

        tag = aliases.get(dm["user"]["id"])
        if tag and tag.upper() in club_by_tag:
            found = ("sure", club_by_tag[tag.upper()])

        if not found:
            for n in names:
                nn = norm(n)
                for cn, m in club_norm:
                    if nn and nn == cn:
                        found = ("sure", m)
                        break
                if found:
                    break

        if not found:
            for n in names:
                nn = norm(n)
                if len(nn) < 4:
                    continue
                for cn, m in club_norm:
                    if len(cn) >= 4 and (nn in cn or cn in nn):
                        found = ("probable", m)
                        break
                if found:
                    break

        if found and found[0] == "sure":
            sure.append((label, found[1]["name"]))
            matched_tags.add(found[1]["tag"].upper())
        elif found:
            probable.append((label, found[1]["name"]))
            matched_tags.add(found[1]["tag"].upper())
        else:
            not_in_club.append(label)

    club_not_discord = [
        m["name"] for m in club_members if m["tag"].upper() not in matched_tags
    ]
    return sure, probable, not_in_club, club_not_discord


def field_text(lines, limit=1000):
    if not lines:
        return "Personne"
    out, used = [], 0
    for i, line in enumerate(lines):
        if used + len(line) + 1 > limit - 30:
            out.append(f"… et {len(lines) - i} autres")
            break
        out.append(line)
        used += len(line) + 1
    return "\n".join(out)


def build_embed(sure, probable, not_in_club, club_not_discord):
    sure_l = [f"**{d}**" if d == c else f"**{d}** → {c}" for d, c in sorted(sure)]
    prob_l = [f"**{d}** ≈ {c}" for d, c in sorted(probable)]
    return {
        "title": REPORT_TITLE,
        "color": 0x3498DB,
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "fields": [
            {"name": f"✅ Sur Discord et dans le club ({len(sure)})", "value": field_text(sure_l)},
            {"name": f"❓ À vérifier ({len(probable)})", "value": field_text(prob_l)},
            {"name": f"❌ Sur Discord, pas dans le club ({len(not_in_club)})", "value": field_text(sorted(not_in_club))},
            {"name": f"👤 Dans le club, pas trouvés sur Discord ({len(club_not_discord)})", "value": field_text(sorted(club_not_discord))},
        ],
        "footer": {"text": "Comparaison par pseudo · corrections possibles via aliases.json"},
    }


async def main():
    token = os.environ["DISCORD_TOKEN"].strip().strip('"').removeprefix("Bot ").strip()
    brawl_key = os.environ["BRAWL_API_KEY"].strip().strip('"')
    club_tag = os.environ["CLUB_TAG"].strip().upper().replace("#", "")
    guild_id = os.environ["GUILD_ID"].strip()
    channel_id = os.environ["REPORT_CHANNEL_ID"].strip()
    api = os.getenv("API_BASE") or "https://api.brawlstars.com/v1"
    headers = {"Authorization": f"Bot {token}", "User-Agent": "DiscordBot (club-members, 1.0)"}

    aliases = {}
    if os.path.exists("aliases.json"):
        with open("aliases.json", encoding="utf-8") as f:
            aliases = json.load(f)

    async with aiohttp.ClientSession() as session:
        async def discord(method, path, **kw):
            async with session.request(method, DISCORD + path, headers=headers, **kw) as r:
                if r.status >= 300:
                    sys.exit(f"[Discord] {r.status} sur {path}: {await r.text()}")
                return await r.json()

        async with session.get(
            f"{api}/clubs/%23{club_tag}", headers={"Authorization": f"Bearer {brawl_key}"}
        ) as r:
            if r.status != 200:
                sys.exit(f"[API] {r.status}: {await r.text()}")
            club_members = (await r.json())["members"]

        members, after = [], "0"
        while True:
            page = await discord(
                "GET", f"/guilds/{guild_id}/members", params={"limit": 1000, "after": after}
            )
            members += page
            if len(page) < 1000:
                break
            after = page[-1]["user"]["id"]

        embed = build_embed(*compare(members, club_members, aliases))

        me = await discord("GET", "/users/@me")
        recent = await discord("GET", f"/channels/{channel_id}/messages", params={"limit": 50})
        mine = next(
            (m for m in recent
             if m["author"]["id"] == me["id"] and m.get("embeds")
             and m["embeds"][0].get("title") == REPORT_TITLE),
            None,
        )
        if mine:
            await discord("PATCH", f"/channels/{channel_id}/messages/{mine['id']}", json={"embeds": [embed]})
            print("Rapport mis à jour.")
        else:
            await discord("POST", f"/channels/{channel_id}/messages", json={"embeds": [embed]})
            print("Rapport posté.")


if __name__ == "__main__":
    asyncio.run(main())
