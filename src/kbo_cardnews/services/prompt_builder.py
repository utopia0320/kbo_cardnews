from datetime import datetime
THEMES = {
 "blue_gold_stadium":"deep cobalt blue and championship gold, premium broadcast graphics",
 "electric_blue":"electric blue neon and lightning energy",
 "orange_fire":"orange fire and explosive sparks",
 "rainy_night":"heavy rain, wet stadium reflections, cinematic blue",
 "championship_gold":"luxurious black and gold championship atmosphere",
 "crimson_rivalry":"crimson red and navy rivalry atmosphere"
}
def choose_theme(date_text, themes): return themes[int(date_text.replace("-", "")) % len(themes)]
def build_prompt(result, theme):
    refs=[]
    for i,g in enumerate(result.games,1):
        state = f"cancelled due to {g.reason or 'weather'}" if g.status == "CANCELLED" else f"final score {g.away_score} to {g.home_score}"
        refs.append(f"Section {i}: {g.away} versus {g.home}, {state}, {g.stadium}.")
    return f"""Create a premium 9:16 Korean professional baseball result poster BACKGROUND.
Visual quality: major sports broadcaster, cinematic sports photography, polished 3D graphics.
Art direction: {THEMES.get(theme, theme)}.

Composition:
- Reserve top 18% for a huge title.
- Create exactly {len(result.games)} stacked cinematic matchup sections.
- Each section has a dynamic fictional Korean baseball player or anonymous helmeted silhouette, stadium lights, particles and team-color energy.
- Leave a clean dark scoreboard rectangle in the center/right of every section.
- Never draw readable text, letters, numbers, scores, team logos, watermarks, sponsors, or recognizable real-player faces.
- Keep subjects away from scoreboard rectangles.

Mood references only; do not render these words or numbers:
{chr(10).join(refs)}

Output only finished background artwork."""
