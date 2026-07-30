from __future__ import annotations

import random
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter, ImageFont

TEAM_COLORS = {
    "KIA": "#e61e2b",
    "삼성": "#1677d2",
    "LG": "#c30452",
    "두산": "#171c38",
    "KT": "#222222",
    "SSG": "#ce0e2d",
    "롯데": "#092c5c",
    "한화": "#f36f21",
    "NC": "#244b8f",
    "키움": "#7b1734",
}


def font(size, bold=True):
    paths = [
        "/assets/KBO_Dia_Gothic_TTF/KBO_Dia_Gothic_bold.ttf" if bold else "/assets/KBO_Dia_Gothic_TTF/KBO_Dia_Gothic_bold.ttf",
        "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    ]
    for p in paths:
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


def fit(im, size):
    s = max(size[0] / im.width, size[1] / im.height)
    im = im.resize(
        (int(im.width * s), int(im.height * s)), Image.Resampling.LANCZOS
    )
    x = (im.width - size[0]) // 2
    y = (im.height - size[1]) // 2
    return im.crop((x, y, x + size[0], y + size[1]))


def center(d, box, text, f, fill, stroke=0):
    b = d.textbbox((0, 0), text, font=f, stroke_width=stroke)
    w, h = b[2] - b[0], b[3] - b[1]
    d.text(
        ((box[0] + box[2] - w) / 2, (box[1] + box[3] - h) / 2 - b[1]),
        text,
        font=f,
        fill=fill,
        stroke_width=stroke,
        stroke_fill="#000",
    )


def stadium_label(stadium: str | None) -> str:
    name = (stadium or "KBO").strip()
    return name if name.endswith("구장") else f"{name} 구장"


def get_random_image_from_folder(folder_path: Path, target_size: tuple[int, int]) -> Image.Image | None:
    """지정된 폴더에서 무작위로 이미지 1장을 뽑아 target_size에 맞춰 리사이즈/크롭합니다."""
    if folder_path.exists():
        images = [
            p for p in folder_path.iterdir()
            if p.is_file()
            and p.name.lower() != "rogo.png"
            and p.suffix.lower() in {".png", ".jpg", ".jpeg", ".webp"}
        ]
        if images:
            selected = random.choice(images)
            img = Image.open(selected).convert("RGBA")
            return fit(img, target_size)
    return None


def get_team_logo(backgrounds_dir: Path, team: str, target_size: tuple[int, int]) -> Image.Image | None:
    logo_path = backgrounds_dir / team / "rogo.png"
    if not logo_path.exists():
        return None

    logo = Image.open(logo_path).convert("RGBA")
    logo.thumbnail(target_size, Image.Resampling.LANCZOS)
    canvas = Image.new("RGBA", target_size, (0, 0, 0, 0))
    x = (target_size[0] - logo.width) // 2
    y = (target_size[1] - logo.height) // 2
    canvas.alpha_composite(logo, (x, y))
    return canvas


def compose(background, result, output, width=1080, height=1920):
    root_dir = Path(background).parent.parent.parent
    backgrounds_dir = root_dir / "assets" / "backgrounds"

    # 1. 전체 메인 배경 (assets/backgrounds/fullbackground/ 폴더에서 우선 추출)
    full_bg_dir = backgrounds_dir / "fullbackground"
    full_bg = get_random_image_from_folder(full_bg_dir, (width, height))

    if full_bg:
        base = full_bg.convert("RGBA")
    else:
        base = fit(Image.open(background).convert("RGB"), (width, height)).convert("RGBA")

    # 어두운 그라데이션 오버레이
    shade = Image.new("RGBA", base.size, (0, 0, 0, 0))
    sd = ImageDraw.Draw(shade)
    sd.rectangle((0, 0, width, height), fill=(0, 5, 20, 45))
    sd.rectangle((0, 0, width, 340), fill=(0, 5, 20, 130))
    base = Image.alpha_composite(base, shade)

    top, bottom, gap = 350, 1765, 14
    n = len(result.games) if result.games else 1
    ph = (bottom - top - gap * (n - 1)) // n

    # 2. 각 카드 박스 내부 이미지 합성
    for i, g in enumerate(result.games):
        y = top + i * (ph + gap)
        x1, x2 = 45, width - 45
        card_w, card_h = x2 - x1, ph

        card_bg = None
        
        # 경기 취소인 경우 cancel 폴더에서 이미지 가져오기
        if getattr(g, "status", None) == "CANCELLED":
            card_bg = get_random_image_from_folder(backgrounds_dir / "cancel", (card_w, card_h))
        else:
            # 정상 경기는 이긴 팀 폴더에서 이미지 가져오기
            winner = None
            try:
                if int(g.away_score) > int(g.home_score):
                    winner = g.away
                elif int(g.home_score) > int(g.away_score):
                    winner = g.home
            except (ValueError, TypeError):
                winner = getattr(g, "away", None)

            if winner:
                card_bg = get_random_image_from_folder(backgrounds_dir / winner, (card_w, card_h))

        # 만약 팀/취소 이미지가 없으면 default 폴더에서 가져옴 (백업)
        if not card_bg:
            card_bg = get_random_image_from_folder(backgrounds_dir / "default", (card_w, card_h))

        # 카드 영역에 이미지 합성 (라운드 둥근 모서리 마스크 적용)
        if card_bg:
            mask = Image.new("L", (card_w, card_h), 0)
            md = ImageDraw.Draw(mask)
            md.rounded_rectangle((0, 0, card_w, card_h), 12, fill=255)
            base.paste(card_bg, (x1, y), mask)

    # 3. 상단 헤더, 점수, 팀명 등 원본 텍스트 합성
    layer = Image.new("RGBA", base.size, (0, 0, 0, 0))
    d = ImageDraw.Draw(layer)

    _, m, day = result.date.split("-")
    center(d, (40, 30, width - 40, 145), f"KBO {int(m)}월 {int(day)}일", font(90), "#FFD92F", 3)
    center(d, (30, 130, width - 30, 285), "경기 결과", font(112), "#FFFFFF", 5)
    center(d, (100, 280, width - 100, 325), "K B O  L E A G U E  G A M E  R E S U L T S", font(24), "#5AD8FF")

    for i, g in enumerate(result.games):
        y = top + i * (ph + gap)
        x1, x2 = 45, width - 45
        c = TEAM_COLORS.get(g.away, "#1474d4")
        panel_width = int((x2 - x1) * 0.43)
        result_on_right = i % 2 == 0
        panel_x1 = x2 - panel_width - 20 if result_on_right else x1 + 20
        panel_x2 = panel_x1 + panel_width
        panel_y1, panel_y2 = y + 22, y + ph - 20

        # 왼쪽은 선수·팀 배경을 보이고, 오른쪽에는 경기 결과 전용 패널을 둡니다.
        d.rounded_rectangle((x1, y, x2, y + ph), 12, fill=(1, 8, 25, 75), outline=c, width=4)
        d.rectangle((x1 + 5, y + 5, x1 + 15, y + ph - 5), fill=c)
        # 테두리를 직접 그리지 않고, 흐린 광택 레이어를 겹쳐 부드러운 경계를 만듭니다.
        panel_glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(panel_glow)
        glow_draw.rounded_rectangle(
            (panel_x1, panel_y1, panel_x2, panel_y2),
            10,
            outline=(90, 216, 255, 150),
            width=5,
        )
        layer.alpha_composite(panel_glow.filter(ImageFilter.GaussianBlur(8)))
        d.rounded_rectangle((panel_x1, panel_y1, panel_x2, panel_y2), 8, fill=(1, 8, 25, 225))

        # 구장 배지는 텍스트 너비에 맞춰 왼쪽 상단에 짧게 배치합니다.
        badge_font = font(26)
        badge_text = stadium_label(g.stadium)
        badge_box = d.textbbox((0, 0), badge_text, font=badge_font)
        badge_width = badge_box[2] - badge_box[0] + 34
        badge_x1 = x1 + 25 if result_on_right else x2 - 25 - badge_width
        badge_rect = (badge_x1, y + 16, badge_x1 + badge_width, y + 56)
        badge_glow = Image.new("RGBA", base.size, (0, 0, 0, 0))
        glow_draw = ImageDraw.Draw(badge_glow)
        glow_draw.rounded_rectangle(badge_rect, 7, outline=(210, 240, 255, 175), width=3)
        layer.alpha_composite(badge_glow.filter(ImageFilter.GaussianBlur(4)))
        d.rounded_rectangle(badge_rect, 6, fill=(5, 18, 43, 235))
        d.text((badge_x1 + 17, y + 20), badge_text, font=badge_font, fill="#fff")
        if g.status == "CANCELLED":
            center(d, (panel_x1 + 20, y + 40, panel_x2 - 20, y + ph - 60), "경기 취소", font(46), "#fff", 2)
            center(d, (panel_x1 + 20, y + ph - 82, panel_x2 - 20, y + ph - 28), f"({g.reason or '우천'})", font(28), "#6DDCFF")
            center(d, (panel_x1 + 20, y + ph - 125, (panel_x1 + panel_x2) / 2, y + ph - 82), g.away, font(24), "#fff")
            center(d, ((panel_x1 + panel_x2) / 2, y + ph - 125, panel_x2 - 20, y + ph - 82), g.home, font(24), "#fff")
        else:
            row_height = (panel_y2 - panel_y1 - 22) // 2
            logo_size = min(72, row_height - 16)
            rows = ((g.away, g.away_score, "#FFE21A"), (g.home, g.home_score, "#fff"))

            for row_index, (team, score, score_color) in enumerate(rows):
                row_y1 = panel_y1 + 11 + row_index * row_height
                row_y2 = row_y1 + row_height
                logo = get_team_logo(backgrounds_dir, team, (logo_size, logo_size))
                if logo:
                    logo_y = row_y1 + (row_height - logo_size) // 2
                    layer.alpha_composite(logo, (panel_x1 + 16, logo_y))

                team_box = (panel_x1 + logo_size + 28, row_y1, panel_x2 - 112, row_y2)
                score_box = (panel_x2 - 112, row_y1, panel_x2 - 16, row_y2)
                center(d, team_box, team, font(28), "#fff")
                center(d, score_box, str(score), font(74), score_color, 2)

                if row_index == 0:
                    d.line((panel_x1 + 18, row_y2, panel_x2 - 18, row_y2), fill=(90, 216, 255, 80), width=1)

    # 하단 구독 정보
    d.rectangle((0, 1785, width, height), fill=(1, 8, 25, 210))
    subscribe_font = font(42)
    subscribe_left = "구독 & 좋아요"
    subscribe_right = "는 큰 힘이 됩니다!"
    left_box = d.textbbox((0, 0), subscribe_left, font=subscribe_font, stroke_width=2)
    right_box = d.textbbox((0, 0), subscribe_right, font=subscribe_font, stroke_width=2)
    subscribe_width = (left_box[2] - left_box[0]) + (right_box[2] - right_box[0])
    subscribe_x = (width - subscribe_width) / 2
    subscribe_y = 1810 - left_box[1]
    d.text((subscribe_x, subscribe_y), subscribe_left, font=subscribe_font, fill="#FFD92F", stroke_width=2, stroke_fill="#000")
    d.text((subscribe_x + left_box[2] - left_box[0], subscribe_y), subscribe_right, font=subscribe_font, fill="#fff", stroke_width=2, stroke_fill="#000")
    center(d, (120, 1860, width - 120, 1910), "THANK YOU FOR WATCHING", font(21), "#D6E5FF")

    out = Image.alpha_composite(base, layer).convert("RGB")
    output.parent.mkdir(parents=True, exist_ok=True)
    out.save(output, quality=96)
    return output
