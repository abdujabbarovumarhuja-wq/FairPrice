"""Проверенные правовые ссылки; детектор не принимает юридических решений."""
from __future__ import annotations

from copy import deepcopy
from functools import lru_cache
import json
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

REGISTRY_PATH = Path(__file__).resolve().parents[1] / "data" / "legal" / "legal_basis.json"


@lru_cache(maxsize=1)
def _registry() -> dict[str, list[dict[str, Any]]]:
    """Загружаем только локальный реестр; не обращаемся к сети или LLM."""
    data = json.loads(REGISTRY_PATH.read_text(encoding="utf-8"))
    for kind, entries in data.items():
        if not isinstance(entries, list) or not entries:
            raise ValueError(f"Empty legal basis: {kind}")
        for entry in entries:
            url = urlparse(entry["lex_url"])
            if url.scheme != "https" or url.hostname != "lex.uz":
                raise ValueError(f"Unexpected legal source: {kind}")
            if entry["status"] not in {"fact_basis", "signal_basis", "proposal"}:
                raise ValueError(f"Unknown legal status: {kind}")
            if entry["status"] == "proposal" and (entry.get("article") or entry.get("quote_uz")):
                raise ValueError(f"Proposal cannot cite an operative article: {kind}")
    return data


def legal_for(kind: str) -> list[dict[str, Any]]:
    """Возвращаем независимую копию: вызывающий код не меняет реестр."""
    entries = _registry().get(kind)
    if entries:
        return deepcopy(entries)
    # Неизвестный тип не получает выдуманную статью или доказательство вины.
    return [{
        "act": "Tekshirilmagan qoida",
        "act_no": None,
        "date": None,
        "lex_url": "https://lex.uz/",
        "article": None,
        "quote_uz": None,
        "definition_uz": "Ushbu tur uchun tekshirilgan huquqiy asos topilmadi. Havola qonunchilik bazasiga umumiy yoʻllanma, huquqiy dalil emas.",
        "definition_i18n": {
            "uz": "Ushbu tur uchun tekshirilgan huquqiy asos topilmadi. Havola qonunchilik bazasiga umumiy yoʻllanma, huquqiy dalil emas.",
            "ru": "Для этого типа не найдено проверенное правовое основание. Ссылка ведёт на общую базу законодательства и не подтверждает нарушение.",
            "en": "No verified legal basis was found for this type. The link is a general legislation reference, not evidence of a violation.",
        },
        "status": "proposal",
    }]
