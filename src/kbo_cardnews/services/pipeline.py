from __future__ import annotations

import json
from pathlib import Path

from dotenv import load_dotenv

from .prompt_builder import build_prompt, choose_theme
from ..providers.gemini_image import GeminiImageProvider
from kbo_cardnews.providers.local_background import LocalBackgroundProvider
from ..rendering.compositor import compose


def run(result, cfg, root: Path, generate_ai: bool = True, background=None):
    load_dotenv(root / ".env")

    out = root / cfg["app"]["output_dir"] / result.date.replace("-", "")
    out.mkdir(parents=True, exist_ok=True)

    theme = choose_theme(result.date, cfg["design"]["themes"])
    prompt = build_prompt(result, theme)

    (out / "result.json").write_text(
        json.dumps(result.to_dict(), ensure_ascii=False, indent=2),
        encoding="utf-8",
    )
    (out / "prompt.txt").write_text(prompt, encoding="utf-8")

    bg = Path(background) if background else out / "ai-background.png"

    if generate_ai:
        image_cfg = cfg["image"]
        provider_name = image_cfg.get("provider", "local")

        # 1. provider_name 값에 따라 배경 생성을 담당할 객체(provider)를 선택합니다.
        if provider_name == "gemini":
            provider = GeminiImageProvider(
                model=image_cfg["model"],
                aspect_ratio=image_cfg.get("aspect_ratio", "9:16"),
                image_size=image_cfg.get("image_size", "2K"),
            )
            provider.generate(prompt, bg)

        elif provider_name == "local":
            backgrounds_dir = root / image_cfg.get(
                "backgrounds_dir", "assets/backgrounds"
            )
            provider = LocalBackgroundProvider(
                backgrounds_dir=backgrounds_dir,
                selection=image_cfg.get("selection", "random"),
            )

            # result 개체 구조에 맞춰 대표 팀(예: 승리팀 또는 홈팀) 추출
            # (만약 result가 경기 리스트를 들고 있다면 첫 번째 경기의 승팀/홈팀 사용)
            target_team = None
            if hasattr(result, "games") and result.games:
                # 첫 번째 경기의 승리팀(또는 홈팀) 기준
                first_game = result.games[0]
                target_team = getattr(
                    first_game,
                    "winner",
                    getattr(first_game, "home_team", None),
                )
            elif hasattr(result, "home_team"):
                target_team = getattr(
                    result, "winner", getattr(result, "home_team", None)
                )

            # 팀 이름을 전달하여 해당 팀 폴더에서 이미지를 가져오도록 호출
            provider.generate(prompt, bg, team_name=target_team)

        else:
            raise RuntimeError(
                f"지원하지 않는 이미지 공급자입니다: {provider_name}"
            )

        # 2. 선택된 provider로 배경 이미지를 생성/복사합니다.
        # provider.generate(prompt, bg)  # 이미 local provider에서 호출되므로 중복 제거

    if not bg.exists():
        raise RuntimeError(f"배경 이미지가 없습니다: {bg}")

    return compose(
        bg,
        result,
        out / f"KBO_RESULT_{result.date.replace('-', '')}.png",
        cfg["canvas"]["width"],
        cfg["canvas"]["height"],
    )
