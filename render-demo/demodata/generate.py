"""Чтение снимка стандартной синтетической выборки."""
from datetime import datetime, timezone, timedelta
from functools import lru_cache
from pathlib import Path
import json, re
SEED = 42
DEMO_NOW = datetime(2026, 12, 2, 12, 0, tzinfo=timezone.utc)  # «сейчас» внутри демо-набора
STEP = timedelta(hours=12)
HISTORY_STEPS = 60                      # 0..59 — история, 60 — текущий снимок (DEMO_NOW)
T0 = DEMO_NOW - HISTORY_STEPS * STEP    # ровно 30 суток до «сейчас»

# сколько предложений в каждом сценарии
N_FAKE, N_HONEST, N_SYNC, N_OUTLIER = 24, 40, 8, 20
N_GOUGING = 25
# рассрочка (слой E) и остаток/«в корзинах» (слой F): сколько предложений в каждом сценарии
N_INSTALL_BAD, N_INSTALL_OK, N_SCARCITY, N_STOCK_OK = 18, 30, 22, 12
COUNTER_POINTS, COUNTER_STEP_H = 19, 4        # последние 72 часа, замер раз в 4 часа
HERO_ID = "p0027"  # Shokolad, 90 g   # демо-товар сайта покупателя (frontend/consumer-app: карточка «демо» и моки)

_PACK = re.compile(r"^(\d+(?:[.,]\d+)?)\s*(kg|g|l|ml|dona)$")
# Фото товара: frontend/consumer/img/<slug названия товара>.jpg (kungaboqar-yogi.jpg). Старые файлы названы коротко —
# для них псевдонимы. Нет файла — заглушка (см. backend/app/demo.py::_image).
IMAGE_ALIASES = {"kungaboqar-yogi": "yog", "qora-choy": "choy", "telefon": "smartfon", "telefon-pro": "smartfon-pro",
                 "quloqchin": "simsiz-quloqchin", "kir-mashinasi": "kir-yuvish-mashinasi", "paratsetamol": "paratsetamol-500-mg",
                 "ibuprofen": "ibuprofen-200-mg", "drotaverin": "drotaverin-40-mg", "loratadin": "loratadin-10-mg",
                 "setirizin": "setirizin-10-mg", "omeprazol": "omeprazol-20-mg", "termometr": "elektron-termometr",
                 "tonometr": "qon-bosimi-olchagich", "burun-spreyi": "burun-spreyi-dengiz-suvi", "yotal-siropi": "yotal-siropi-osimlik"}


def _ts(i: int) -> datetime:
    return T0 + i * STEP


def _iso(dt: datetime) -> str:
    return dt.isoformat().replace("+00:00", "Z")


# Запасной список (если кеша AI нет): продукты, которые покупают поштучно — цена за штуку (dona), а не за кг.
PIECE_BASES = {"Tuxum", "Non", "Baton", "Lavash"}
UNITS_CACHE = Path(__file__).resolve().parents[1] / "backend" / "data" / "llm" / "units.json"
UNIT_CODES = ("kg", "L", "dona", "pack")


def image_slug(base_name: str) -> str:
    """'Kungaboqar yog'i' -> 'kungaboqar-yogi'; 'Wi-Fi router' -> 'wi-fi-router'."""
    return re.sub(r"[^a-z0-9]+", "-", base_name.lower().replace("'", "")).strip("-")



@lru_cache(maxsize=1)
def build():
    return json.loads(Path(__file__).with_name('catalog.json').read_text('utf-8'))
