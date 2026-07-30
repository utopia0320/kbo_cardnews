from __future__ import annotations

import os
from pathlib import Path
from typing import Any

class GeminiImageProvider:
    """Google Gemini native image-generation provider."""

    def __init__(self, model: str, aspect_ratio: str = "9:16", image_size: str = "2K") -> None:
        api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not api_key:
            raise RuntimeError(
                "GEMINI_API_KEY가 없습니다. Google AI Studio에서 키를 발급한 뒤 "
                ".env 파일에 GEMINI_API_KEY=... 형식으로 설정하세요."
            )
        try:
            from google import genai
        except ImportError as exc:
            raise RuntimeError("google-genai 패키지가 없습니다. pip install -r requirements.txt 를 실행하세요.") from exc
        self._genai = genai
        self.client = genai.Client(api_key=api_key)
        self.model = model
        self.aspect_ratio = aspect_ratio
        self.image_size = image_size

    def generate(self, prompt: str, output: Path) -> Path:
        output.parent.mkdir(parents=True, exist_ok=True)

        try:
            from google.genai import types
            response = self.client.models.generate_content(
                model=self.model,
                contents=[prompt],
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE", "TEXT"],
                    image_config=types.ImageConfig(
                        aspect_ratio=self.aspect_ratio,
                        image_size=self.image_size,
                    ),
                ),
            )
        except Exception as exc:
            message = str(exc)
            lowered = message.lower()
            if "429" in message or "quota" in lowered or "resource_exhausted" in lowered:
                raise RuntimeError(
                    "Gemini 이미지 생성 쿼터가 없거나 한도를 초과했습니다. "
                    "AI Studio의 Usage/Rate limits에서 이미지 모델 쿼터를 확인하세요. "
                    "무료 프로젝트에서 이미지 쿼터가 0이면 다른 사용 가능 모델로 변경하거나, "
                    "기존 배경을 사용하는 compose 명령을 이용해야 합니다."
                ) from exc
            if "not found" in lowered or "404" in message or "unsupported" in lowered:
                raise RuntimeError(
                    f"현재 계정에서 이미지 모델 '{self.model}'을 사용할 수 없습니다. "
                    "AI Studio에서 사용 가능한 이미지 생성 모델명을 확인한 뒤 config.yaml의 "
                    "image.model 값을 변경하세요."
                ) from exc
            raise RuntimeError(f"Gemini 이미지 생성에 실패했습니다: {message}") from exc

        image_bytes = self._extract_image_bytes(response)
        if image_bytes is None:
            text = self._extract_text(response)
            detail = f" 모델 응답: {text[:300]}" if text else ""
            raise RuntimeError("Gemini 응답에 이미지 데이터가 없습니다." + detail)

        output.write_bytes(image_bytes)
        return output

    @staticmethod
    def _extract_image_bytes(response: Any) -> bytes | None:
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            parts = getattr(content, "parts", None) or []
            for part in parts:
                inline_data = getattr(part, "inline_data", None)
                data = getattr(inline_data, "data", None) if inline_data else None
                mime_type = getattr(inline_data, "mime_type", "") if inline_data else ""
                if data and (not mime_type or mime_type.startswith("image/")):
                    return data
        return None

    @staticmethod
    def _extract_text(response: Any) -> str:
        texts: list[str] = []
        candidates = getattr(response, "candidates", None) or []
        for candidate in candidates:
            content = getattr(candidate, "content", None)
            for part in getattr(content, "parts", None) or []:
                text = getattr(part, "text", None)
                if text:
                    texts.append(text)
        return "\n".join(texts)
