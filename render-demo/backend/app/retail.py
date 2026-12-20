"""Архив, оценка только на дату наблюдения. Никаких обновлений или записи."""
from pathlib import Path
import json
_archive = json.loads((Path(__file__).resolve().parents[2]/'demodata/kitchen_archive.json').read_text('utf-8'))
AS_OF = _archive["as_of"]
STORES = _archive["stores"]
STORE_BY_ID = {s["id"]:s for s in STORES}
CHAINS = _archive["chains"]
ONLINE = _archive["online"]
refreshing = False
MAX_AGE = 86400

def inventory(now):
    assert now == AS_OF
    return _archive["prices"]
