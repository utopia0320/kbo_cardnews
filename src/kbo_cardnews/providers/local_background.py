from __future__ import annotations

import random
import shutil
from pathlib import Path


class LocalBackgroundProvider:
    def __init__(
        self,
        backgrounds_dir: Path,
        selection: str = "random",
    ) -> None:
        self.backgrounds_dir = Path(backgrounds_dir)
        self.selection = selection

    def generate(self, prompt: str, output: Path, team_name: str | None = None) -> Path:
        del prompt  # 로컬 배경 모드에서는 프롬프트를 사용하지 않음

        if not self.backgrounds_dir.exists():
            raise RuntimeError(
                f"배경 이미지 폴더가 없습니다: {self.backgrounds_dir}"
            )
        # 1. 팀명이 들어왔고 해당 팀 폴더가 존재하면 그 폴더를 타겟으로 지정
        target_dir = self.backgrounds_dir
        if team_name:
            team_dir = self.backgrounds_dir / team_name
            if team_dir.exists() and any(team_dir.iterdir()):
                target_dir = team_dir
            elif (self.backgrounds_dir / "default").exists():
                target_dir = self.backgrounds_dir / "default"

        # 2. 지정된 폴더에서 이미지 목록 가져오기       
        backgrounds = [
            path
            for path in target_dir.iterdir()
            if path.is_file()
            and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        ]

        # 팀 폴더에 이미지가 없다면 루트/default 폴더에서 다시 탐색 (안전장치)
        if not backgrounds:
                    backgrounds = [
                        path
                        for path in self.backgrounds_dir.rglob("*")
                        if path.is_file()
                        and path.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
                    ]

        if not backgrounds:
            raise RuntimeError(
                f"사용 가능한 배경 이미지가 없습니다: {self.backgrounds_dir}"
            )
        
        # 3. 이미지 선택 
        if self.selection == "first":
            selected = sorted(backgrounds)[0]
        else:
            selected = random.choice(backgrounds)

        output.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(selected, output)

        return output