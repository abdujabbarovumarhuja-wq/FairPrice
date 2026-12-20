"""Сроки действия сетевых предложений и справочные наблюдения по сетям."""
from datetime import date, datetime, time, timedelta, timezone

TASHKENT = timezone(timedelta(hours=5))


def active(row, now):
    """Срок акции включителен по ташкентскому времени, даже если кэш ещё свежий."""
    try:
        today = datetime.fromtimestamp(now, TASHKENT).date()
        return (date.fromisoformat(row.get("valid_from", "1970-01-01")) <= today
                <= date.fromisoformat(row["valid_until"]))
    except (KeyError, ValueError, TypeError):
        return False


def expires_at(day):
    return datetime.combine(date.fromisoformat(day), time.min, TASHKENT).timestamp() + 86400


# Ручная выписка из открытой таблицы «Narx tahlili», ЦБ Узбекистана.
# Сайт не опрашиваем автоматически. Никогда не используем наблюдения как оферты.
_REPORT_URL = "https://www.narxtahlil.uz/supermarkets/"
_REPORT_DATE = date(2026, 12, 17)
# Цена за 1 кг, кроме масла (1 л). Порядок сетей совпадает с _BRANDS.
_BRANDS = ("korzinka", "havas", "makro")
_REFERENCE = {
    "un": (13245, 13500, 13490),  # Turon, пшеничная высший сорт
    "qoy-goshti": (174990, None, 162990),  # задняя нога
    "kungaboqar-yogi": (22490, None, None),  # Oleyna
    "kartoshka": (5990, 7350, 8490),
    "sabzi": (4490, 4950, 5490),
    "piyoz": (6990, 6550, 7990),
    "pomidor": (24990, 24850, 24490),
    "bodring": (49990, 49850, 51990),
    "shakar": (11995, 13475, 12155),
}


def reference(ingredients, now):
    # По прошествии двух недель оставляем только ссылку на свежую таблицу.
    age = (datetime.fromtimestamp(now, TASHKENT).date() - _REPORT_DATE).days
    rows = []
    if 0 <= age < 14:
        for item in ingredients:
            fid = item["id"]
            if fid in _REFERENCE and not item["pantry"]:
                rows.append(dict(family=fid, unit="l" if item["unit"] == "ml" else "kg",
                                 prices=dict(zip(_BRANDS, _REFERENCE[fid]))))
    return dict(date=_REPORT_DATE.isoformat(), url=_REPORT_URL, rows=rows)
