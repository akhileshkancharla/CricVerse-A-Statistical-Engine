"""Supports the historical and current Cricsheet YAML innings layouts."""
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterator

import yaml


PARSER_VERSION = "1.0"


@dataclass(frozen=True)
class ParsedDelivery:
    sequence: int
    over: int
    ball_label: str
    legal_ball_number: int
    batter: str
    bowler: str
    non_striker: str
    batter_runs: int
    total_runs: int
    extras: dict[str, int]
    wickets: list[dict[str, Any]]
    is_legal: bool


def load_match(path: Path) -> dict[str, Any]:
    with path.open(encoding="utf-8") as source:
        data = yaml.safe_load(source)
    if not isinstance(data, dict) or not isinstance(data.get("info"), dict):
        raise ValueError("YAML is missing an info mapping")
    return data


def iter_deliveries(match: dict[str, Any]) -> Iterator[tuple[int, str, list[ParsedDelivery]]]:
    innings_items = match.get("innings", [])
    for innings_number, innings in enumerate(innings_items, start=1):
        if "team" in innings:  # modern Cricsheet format
            team, raw_overs = innings["team"], innings.get("overs", [])
            raw_deliveries = []
            for over in raw_overs:
                for index, delivery in enumerate(over.get("deliveries", []), start=1):
                    raw_deliveries.append((str(over.get("over", 0)) + f".{index}", delivery))
        else:  # historical Cricsheet format: [{"1st innings": {team, deliveries}}]
            _, content = next(iter(innings.items()))
            team, raw_deliveries = content["team"], []
            for item in content.get("deliveries", []):
                label, delivery = next(iter(item.items()))
                raw_deliveries.append((str(label), delivery))
        parsed, legal_balls = [], 0
        for sequence, (label, delivery) in enumerate(raw_deliveries, start=1):
            extras = delivery.get("extras", {}) or {}
            is_legal = not any(key in extras for key in ("wides", "noballs"))
            if is_legal:
                legal_balls += 1
            runs = delivery.get("runs", {}) or {}
            parsed.append(ParsedDelivery(sequence, int(label.split(".")[0]), label, legal_balls, delivery.get("batter", delivery.get("batsman", "")), delivery.get("bowler", ""), delivery.get("non_striker", ""), int(runs.get("batter", runs.get("batsman", 0))), int(runs.get("total", 0)), extras, delivery.get("wickets", ([delivery["wicket"]] if delivery.get("wicket") else [])), is_legal))
        yield innings_number, team, parsed
