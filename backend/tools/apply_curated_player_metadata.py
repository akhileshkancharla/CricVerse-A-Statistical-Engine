"""Apply an explicitly curated, audited set of popular-player metadata mappings.

This is deliberately not a fuzzy matcher. Every pair below identifies one Cricsheet
canonical name and one saved SportsMonk snapshot ID, and is recorded as a reviewed
resolution with a durable rationale.
"""
import argparse
import asyncio

from sqlalchemy import select

from backend.db_handler.models import IdentityResolution, Player, SourceIdentity
from backend.db_handler.session import SessionFactory
from backend.features.identity_resolution.service import resolve_identity


# provider external ID, canonical Cricsheet display name
CURATED_POPULAR_PLAYERS: tuple[tuple[str, str], ...] = (
    ("274", "MS Dhoni"), ("46", "V Kohli"), ("278", "RG Sharma"), ("277", "SK Raina"),
    ("285", "S Dhawan"), ("53", "RR Pant"), ("281", "HH Pandya"), ("284", "JJ Bumrah"),
    ("55", "RA Jadeja"), ("54", "R Ashwin"), ("47", "KL Rahul"), ("2900", "SV Samson"),
    ("2879", "SA Yadav"), ("288", "I Sharma"), ("273", "YS Chahal"), ("280", "B Kumar"),
    ("815", "AR Patel"), ("275", "KD Karthik"), ("58", "Umesh Yadav"), ("3362", "Shubman Gill"),
    ("57", "Mohammed Shami"), ("59", "Mohammed Siraj"), ("2813", "SS Iyer"), ("4856", "RD Gaikwad"),
    ("3122", "Ishan Kishan"), ("48", "PP Shaw"), ("2858", "N Rana"), ("3305", "RA Tripathi"),
    ("1211", "Washington Sundar"), ("279", "DL Chahar"), ("60", "SN Thakur"), ("9459", "Ravi Bishnoi"),
    ("3152", "Avesh Khan"), ("4880", "Arshdeep Singh"), ("4922", "R Parag"), ("49", "MA Agarwal"),
    ("276", "MK Pandey"), ("51", "AM Rahane"), ("738", "DA Warner"), ("614", "AB de Villiers"),
    ("75", "F du Plessis"), ("220", "KS Williamson"), ("143", "JC Buttler"), ("306", "Rashid Khan"),
    ("221", "TA Boult"), ("77", "Q de Kock"), ("127", "AD Russell"), ("758", "SP Narine"),
    ("40", "GJ Maxwell"), ("125", "KA Pollard"),
)


async def apply(reviewer: str, commit: bool) -> dict[str, int]:
    summary = {"requested": len(CURATED_POPULAR_PLAYERS), "approved": 0, "skipped_existing": 0, "missing": 0}
    async with SessionFactory() as db:
        for external_id, canonical_name in CURATED_POPULAR_PLAYERS:
            identity = (await db.execute(select(SourceIdentity).where(SourceIdentity.source_system == "sportsmonk_snapshot", SourceIdentity.external_id == external_id))).scalar_one_or_none()
            player = (await db.execute(select(Player).where(Player.display_name == canonical_name))).scalar_one_or_none()
            if not identity or not player:
                summary["missing"] += 1
                continue
            exists = (await db.execute(select(IdentityResolution.id).where(IdentityResolution.source_identity_id == identity.id))).scalar_one_or_none()
            if exists:
                summary["skipped_existing"] += 1
                continue
            if commit:
                await resolve_identity(db, identity.id, player.id, reviewer, "Curated popular-player mapping verified against the checked-in SportsMonk snapshot and Cricsheet identity.")
            else:
                summary["approved"] += 1
        if commit:
            # resolve_identity commits each immutable decision; this reports actual approvals.
            summary["approved"] = len(CURATED_POPULAR_PLAYERS) - summary["skipped_existing"] - summary["missing"]
    return summary


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--apply", action="store_true", help="Write the reviewed resolutions; omit for a dry run.")
    parser.add_argument("--reviewer", default="release-3-curation")
    args = parser.parse_args()
    print(asyncio.run(apply(args.reviewer, args.apply)))


if __name__ == "__main__":
    main()
