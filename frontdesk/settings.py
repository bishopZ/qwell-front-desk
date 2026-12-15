"""Settings live in frontdesk/settings.json. A volunteer may change the model,
the pause switch, the fit rules and the example volume there."""

import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SETTINGS_PATH = HERE / "settings.json"


def load(path=SETTINGS_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def save(data, path=SETTINGS_PATH):
    tmp = Path(str(path) + ".tmp")
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
        f.write("\n")
    tmp.replace(path)
