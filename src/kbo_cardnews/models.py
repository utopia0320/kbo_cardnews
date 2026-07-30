from dataclasses import dataclass, asdict
from typing import Any

@dataclass(slots=True)
class GameResult:
    stadium: str
    away: str
    home: str
    away_score: int | None = None
    home_score: int | None = None
    status: str = "FINAL"
    reason: str | None = None
    @classmethod
    def from_dict(cls, raw: dict[str, Any]): return cls(**raw)
    def to_dict(self): return asdict(self)

@dataclass(slots=True)
class DailyResult:
    date: str
    games: list[GameResult]
    @classmethod
    def from_dict(cls, raw): return cls(raw["date"], [GameResult.from_dict(x) for x in raw["games"]])
    def to_dict(self): return {"date": self.date, "games": [g.to_dict() for g in self.games]}
