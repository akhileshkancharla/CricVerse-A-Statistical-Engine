from dataclasses import dataclass


@dataclass(frozen=True)
class ResolvedIdentity:
    source_id: str | None
    display_name: str
    confidence: str


class PlayerResolver:
    """Only registry IDs and curated aliases are automatically resolved."""
    def __init__(self, aliases: dict[str, str] | None = None):
        self.aliases = aliases or {}

    def resolve(self, name: str, registry: dict[str, str]) -> ResolvedIdentity:
        return ResolvedIdentity(registry.get(name), self.aliases.get(name, name), "verified" if name in registry or name in self.aliases else "unreviewed")
