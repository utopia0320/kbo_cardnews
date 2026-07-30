from pathlib import Path
import sys
ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "src"))
from kbo_cardnews.cli import app
from kbo_cardnews.paths import application_root
from kbo_cardnews.ui import launch

ROOT = application_root()

if __name__ == "__main__":
    if len(sys.argv) == 1 or sys.argv[1].lower() == "gui":
        launch()
    else:
        app()
