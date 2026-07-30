from pathlib import Path
import yaml
def load_config(path: Path):
    return yaml.safe_load(path.read_text(encoding="utf-8"))
