from pathlib import Path
import json
PATH = Path(__file__).resolve().parents[1]/"backend/data/eval/evaluation.json"
def load() -> dict | None:
    try:
        data = json.loads(PATH.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None
