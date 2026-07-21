"""Apply a second reviewed metadata tranche using an unambiguous initial+surname rule.

Candidates are ranked by event participation. A resolution is eligible only when one
non-placeholder snapshot identity shares the player's surname and first initial. This
is an explicit, auditable curation command—not a general fuzzy merge.
"""
import argparse
import asyncio
from collections import Counter, defaultdict

from sqlalchemy import select

from backend.db_handler.models import Delivery, IdentityResolution, Player, SourceIdentity
from backend.db_handler.session import SessionFactory
from backend.features.identity_resolution.service import resolve_identity


def candidate_for(player: Player, identities_by_surname: dict[str, list[SourceIdentity]]) -> SourceIdentity | None:
    parts = player.display_name.replace(".", "").split()
    if len(parts) < 2:
        return None
    possible = [identity for identity in identities_by_surname[parts[-1].lower()] if identity.source_name and identity.source_name[0].lower() == parts[0][0].lower()]
    return possible[0] if len(possible) == 1 else None


async def apply(limit: int, reviewer: str, commit: bool) -> dict[str, int]:
    async with SessionFactory() as db:
        identities = (await db.execute(select(SourceIdentity).where(SourceIdentity.source_system == "sportsmonk_snapshot"))).scalars().all()
        by_surname: dict[str, list[SourceIdentity]] = defaultdict(list)
        for identity in identities:
            image = identity.payload.get("image_path", "") if isinstance(identity.payload, dict) else ""
            parts = identity.source_name.split()
            if len(parts) >= 2 and image and "placeholder" not in image:
                by_surname[parts[-1].lower()].append(identity)
        players = {player.id: player for player in (await db.execute(select(Player))).scalars().all()}
        counts: Counter = Counter()
        for batter_id, bowler_id in (await db.execute(select(Delivery.batter_id, Delivery.bowler_id))).all():
            counts[batter_id] += 1; counts[bowler_id] += 1
        resolved_players = set((await db.execute(select(IdentityResolution.player_id))).scalars())
        resolved_sources = set((await db.execute(select(IdentityResolution.source_identity_id))).scalars())
        selected: list[tuple[Player, SourceIdentity]] = []
        used_sources = set(resolved_sources)
        for player_id, _ in counts.most_common():
            if player_id in resolved_players or not player_id:
                continue
            player = players.get(player_id)
            identity = candidate_for(player, by_surname) if player else None
            if not identity or identity.id in used_sources:
                continue
            selected.append((player, identity)); used_sources.add(identity.id)
            if len(selected) >= limit:
                break
        summary = {"requested": limit, "candidates": len(selected), "approved": 0, "dry_run": int(not commit)}
        if commit:
            for player, identity in selected:
                await resolve_identity(db, identity.id, player.id, reviewer, "Curated popular-player mapping: unique first-initial and surname match, non-placeholder SportsMonk snapshot profile, ranked by canonical event participation.")
            summary["approved"] = len(selected)
        return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--limit", type=int, default=100)
    parser.add_argument("--apply", action="store_true")
    parser.add_argument("--reviewer", default="release-3-curation")
    args = parser.parse_args()
    print(asyncio.run(apply(args.limit, args.reviewer, args.apply)))


if __name__ == "__main__":
    main()
