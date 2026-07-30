from __future__ import annotations

from dataclasses import dataclass, asdict
from typing import List, Optional


@dataclass
class GameResult:
    stadium: str
    away: str
    home: str
    away_score: Optional[int] = None
    home_score: Optional[int] = None
    status: str = "FINAL"
    reason: Optional[str] = None

    def to_dict(self):
        return asdict(self)


@dataclass
class DailyResult:
    date: str
    games: List[GameResult]

    def to_dict(self):
        return {
            "date": self.date,
            "games": [g.to_dict() for g in self.games],
        }

    @classmethod
    def from_dict(cls, data: dict) -> DailyResult:
        games = [
            GameResult(
                stadium=g.get("stadium", ""),
                away=g.get("away", ""),
                home=g.get("home", ""),
                away_score=g.get("away_score"),
                home_score=g.get("home_score"),
                status=g.get("status", "FINAL"),
                reason=g.get("reason"),
            )
            for g in data.get("games", [])
        ]
        return cls(date=data.get("date", ""), games=games)