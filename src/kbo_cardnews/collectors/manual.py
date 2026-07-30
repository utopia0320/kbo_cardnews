import json
from pathlib import Path
from ..models import DailyResult

def collect(path: Path):
    data = json.loads(path.read_text(encoding="utf-8"))
    
    # from_dict 메서드가 있으면 호출, 없으면 수동 변환
    if hasattr(DailyResult, "from_dict"):
        return DailyResult.from_dict(data)
    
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
    return DailyResult(date=data.get("date", ""), games=games)
