"""Idempotent, auditable YAML ingestion. One failed file never aborts its run."""
import hashlib
import json
from datetime import date, datetime, timezone
from pathlib import Path
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from backend.db_handler.models import (
    Delivery, ImportRun, Innings, Match, Player, PlayerAlias, SourceFile, Team,
    ValidationFinding, Venue,
)
from backend.features.pipeline.parser import PARSER_VERSION, iter_deliveries, load_match
from backend.features.pipeline.reference_data import canonical_team_name, canonical_venue_name


async def _get_or_create(session: AsyncSession, model, lookup: dict, values: dict):
    item = (await session.execute(select(model).filter_by(**lookup))).scalar_one_or_none()
    if item:
        return item
    item = model(**values)
    session.add(item)
    await session.flush()
    return item


async def ingest_file(session: AsyncSession, path: Path, root: Path, import_run_id: UUID) -> str:
    payload = load_match(path)
    content_hash, relative_path = hashlib.sha256(path.read_bytes()).hexdigest(), str(path.relative_to(root))
    existing = (await session.execute(select(SourceFile).where(SourceFile.relative_path == relative_path))).scalar_one_or_none()
    if existing and existing.sha256 == content_hash:
        return "skipped"
    if existing:
        raise ValueError("source_changed: source path already has a different immutable content hash")
    source = SourceFile(relative_path=relative_path, sha256=content_hash, parser_version=PARSER_VERSION, raw_payload=json.loads(json.dumps(payload, default=str)), import_run_id=import_run_id)
    session.add(source)
    await session.flush()
    info, registry = payload["info"], payload["info"].get("registry", {}).get("people", {})
    team_values = []
    for name in info.get("teams", []):
        name = canonical_team_name(name)
        team_values.append(await _get_or_create(session, Team, {"name": name}, {"name": name}))
    venue_name = canonical_venue_name(info.get("venue", "Unknown venue"))
    venue = await _get_or_create(session, Venue, {"name": venue_name}, {"name": venue_name, "city": info.get("city")})
    dates = info.get("dates", [])
    match = Match(source_match_id=path.stem, source_file_id=source.id, match_date=date.fromisoformat(str(dates[0])) if dates else None, season=str(info.get("season", "")) or None, venue_id=venue.id, team_a_id=team_values[0].id if team_values else None, team_b_id=team_values[1].id if len(team_values) > 1 else None, outcome={"result": info.get("outcome", {}), "toss": info.get("toss", {})})
    session.add(match)
    await session.flush()
    players: dict[str, Player] = {}

    async def player_for(name: str) -> Player:
        if not name:
            raise ValueError("invalid_delivery: delivery has no player name")
        if name in players:
            return players[name]
        source_id = registry.get(name)
        player = (await session.execute(select(Player).where(Player.cricsheet_id == source_id))).scalar_one_or_none() if source_id else None
        if not player:
            player = Player(display_name=name, cricsheet_id=source_id)
            session.add(player)
            await session.flush()
        players[name] = player
        alias = (await session.execute(select(PlayerAlias).where(PlayerAlias.player_id == player.id, PlayerAlias.alias == name, PlayerAlias.source == "cricsheet"))).scalar_one_or_none()
        if not alias:
            session.add(PlayerAlias(player_id=player.id, alias=name))
        return player

    team_map, previous_total = {team.name: team for team in team_values}, None
    for number, team_name, deliveries in iter_deliveries(payload):
        team_name = canonical_team_name(team_name)
        innings = Innings(match_id=match.id, number=number, batting_team_id=team_map.get(team_name).id if team_name in team_map else None, target_runs=(previous_total + 1 if number > 1 and previous_total is not None else None), target_balls=int(info.get("overs", 20)) * 6)
        session.add(innings)
        await session.flush()
        for item in deliveries:
            batter, bowler, non_striker = await player_for(item.batter), await player_for(item.bowler), await player_for(item.non_striker)
            session.add(Delivery(innings_id=innings.id, sequence=item.sequence, over_number=item.over, ball_label=item.ball_label, legal_ball_number=item.legal_ball_number, batter_id=batter.id, bowler_id=bowler.id, non_striker_id=non_striker.id, batter_runs=item.batter_runs, total_runs=item.total_runs, extras=item.extras, wickets=item.wickets, is_legal=item.is_legal))
        previous_total = sum(item.total_runs for item in deliveries)
    return "ingested"


async def ingest_directory(session: AsyncSession, directory: Path) -> dict[str, int | str]:
    run = ImportRun(kind="yaml_ingestion", status="running", input_version=f"{PARSER_VERSION}:{directory}")
    session.add(run)
    await session.commit()
    run_id = run.id
    summary: dict[str, int | str] = {"ingested": 0, "skipped": 0, "failed": 0, "run_id": str(run_id)}
    for path in sorted(directory.glob("*.yaml")):
        try:
            async with session.begin():
                outcome = await ingest_file(session, path, directory, run_id)
                summary[outcome] = int(summary[outcome]) + 1
        except Exception as exc:
            async with session.begin():
                session.add(ValidationFinding(import_run_id=run_id, severity="error", code=str(exc).split(":", 1)[0], source_path=str(path.relative_to(directory)), detail={"message": str(exc)}))
                summary["failed"] = int(summary["failed"]) + 1
    run = await session.get(ImportRun, run_id)
    run.status, run.finished_at, run.summary = "completed" if not summary["failed"] else "completed_with_findings", datetime.now(timezone.utc), summary
    await session.commit()
    return summary
