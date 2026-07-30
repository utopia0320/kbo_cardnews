from __future__ import annotations

import json
import re
from datetime import date

import requests
from bs4 import BeautifulSoup

from ..models.game import DailyResult, GameResult

KBO_MONTH_SCHEDULE_URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetMonthSchedule"
KBO_SCHEDULE_LIST_URL = "https://www.koreabaseball.com/ws/Schedule.asmx/GetScheduleList"
KBO_SCHEDULE_PAGE_URL = "https://www.koreabaseball.com/Schedule/Schedule.aspx"
TEAMS = ("KIA", "삼성", "LG", "두산", "KT", "SSG", "롯데", "한화", "NC", "키움")
TEAM_PATTERN = "|".join(sorted(map(re.escape, TEAMS), key=len, reverse=True))
GAME_PATTERN = re.compile(
    rf"^\s*({TEAM_PATTERN})\s*(?:(\d+)\s*(?::|vs)\s*(\d+)|:)?\s*({TEAM_PATTERN})"
)
STADIUM_PATTERN = re.compile(r"\[([^\]]+)\]")


def collect(target_date: date | None = None) -> DailyResult:
    """Collect completed or cancelled KBO games for a single date.

    The schedule page itself always renders the current month. Its year/month controls
    load this endpoint asynchronously, so query parameters on Schedule.aspx cannot be
    used to retrieve historical results.
    """
    target = target_date or date.today()
    schedule_html = _fetch_month_schedule(target)
    games = _parse_games(schedule_html, target)
    stadiums = _fetch_stadiums(target)

    for game in games:
        game.stadium = stadiums.get((game.away, game.home), game.stadium)

    if not games:
        raise RuntimeError(
            f"{target:%Y-%m-%d} 날짜의 KBO 경기 결과를 찾을 수 없습니다.\n"
            "1) 경기가 없는 날(월요일/비시즌)인지 확인해 보세요.\n"
            "2) 테스트 시에는 --input data/manual.json 옵션을 사용하세요."
        )

    return DailyResult(target.isoformat(), games[:5])


def _fetch_month_schedule(target: date) -> str:
    headers = _request_headers()
    data = _schedule_request_data(target)

    try:
        response = requests.post(KBO_MONTH_SCHEDULE_URL, data=data, headers=headers, timeout=20)
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, json.JSONDecodeError) as error:
        raise RuntimeError(f"KBO 일정 수집 실패 상세 오류: {error}") from error

    return "".join(
        f"<td>{cell['Text']}</td>"
        for row in payload.get("rows", [])
        for cell in row.get("row", [])
        if isinstance(cell.get("Text"), str)
    )


def _fetch_stadiums(target: date) -> dict[tuple[str, str], str]:
    """Fetch stadiums from the list endpoint, which includes the stadium column."""
    session = requests.Session()

    try:
        session.get(KBO_SCHEDULE_PAGE_URL, headers={"User-Agent": "Mozilla/5.0"}, timeout=20).raise_for_status()
        response = session.post(
            KBO_SCHEDULE_LIST_URL,
            data={**_schedule_request_data(target), "teamId": ""},
            headers=_request_headers(),
            timeout=20,
        )
        response.raise_for_status()
        payload = response.json()
    except (requests.RequestException, json.JSONDecodeError):
        return {}

    stadiums: dict[tuple[str, str], str] = {}
    is_target_date = False
    target_label = f"{target.month:02d}.{target.day:02d}"

    for schedule_row in payload.get("rows", []):
        cells = schedule_row.get("row", [])
        if not cells:
            continue

        day_cell = next((cell for cell in cells if cell.get("Class") == "day"), None)
        if day_cell is not None:
            is_target_date = target_label in _plain_text(day_cell.get("Text", ""))
        if not is_target_date:
            continue

        play_index = next(
            (index for index, cell in enumerate(cells) if cell.get("Class") == "play"),
            None,
        )
        if play_index is None or play_index + 5 >= len(cells):
            continue

        match = GAME_PATTERN.match(_plain_text(cells[play_index].get("Text", "")))
        stadium = _plain_text(cells[play_index + 5].get("Text", ""))
        if match is not None and stadium:
            away, _, _, home = match.groups()
            stadiums[(away, home)] = stadium

    return stadiums


def _request_headers() -> dict[str, str]:
    return {
        "User-Agent": "Mozilla/5.0",
        "Referer": KBO_SCHEDULE_PAGE_URL,
        "Origin": "https://www.koreabaseball.com",
        "X-Requested-With": "XMLHttpRequest",
        "Accept": "application/json, text/javascript, */*; q=0.01",
    }


def _schedule_request_data(target: date) -> dict[str, str]:
    return {
        "leId": "1",
        "srIdList": "0,9,6",
        "seasonId": str(target.year),
        "gameMonth": f"{target.month:02d}",
    }


def _plain_text(html: str) -> str:
    return BeautifulSoup(html, "html.parser").get_text(" ", strip=True)


def _parse_games(schedule_html: str, target: date) -> list[GameResult]:
    soup = BeautifulSoup(schedule_html, "html.parser")
    target_day = str(target.day)
    games: list[GameResult] = []

    for cell in soup.find_all("td"):
        day = cell.select_one("li.dayNum")
        if day is None or day.get_text(strip=True) != target_day:
            continue

        for game in cell.find_all("li"):
            if "dayNum" in game.get("class", []):
                continue

            parsed_game = _parse_game(game.get_text(" ", strip=True), game.get("class", []))
            if parsed_game:
                games.append(parsed_game)

    return games


def _parse_game(text: str, classes: list[str]) -> GameResult | None:
    match = GAME_PATTERN.match(text)
    if match is None:
        return None

    away, away_score, home_score, home = match.groups()
    is_cancelled = "rainCancel" in classes or away_score is None
    stadium_match = STADIUM_PATTERN.search(text)

    return GameResult(
        stadium=stadium_match.group(1) if stadium_match else "KBO 구장",
        away=away,
        home=home,
        away_score=None if is_cancelled else int(away_score),
        home_score=None if is_cancelled else int(home_score),
        status="CANCELLED" if is_cancelled else "FINAL",
        reason="우천취소" if is_cancelled else None,
    )
