# FairPrice AI — Real Uzbekistan Retail Price Database

Реальная база цен по магазинам, супермаркетам, маркетплейсам и аптекам Узбекистана (валюта `UZS`), собранная для платформы **FairPrice AI** (`https://fairprice-ai-json.onrender.com/`).

## Сводка по базе (срез на 2026-12-19)

| Показатель | Значение |
|---|---:|
| Всего реальных ценовых предложений (`offers`) | **24 720** |
| Уникальных товарных семейств (`families`) | **23 073** |
| Реальных сетей, магазинов и аптек (`stores`) | **27** |
| Товаров, сопоставленных в 2+ магазинах (`cross_store_matches`) | **427** |
| Предложений с EAN-штрихкодом (`barcode`) | **9 555** |
| Предложений с ценой за единицу (`unit_price`: сум/кг, сум/л, сум/шт) | **11 628** |
| Предложений с определённым брендом | **14 510** |
| Предложений со скидкой (`old_price > price`) | **2 058** |
| Подтверждённых реальных скидок (`promo_verdict = real`) | **1 774** |
| Подозрительных скидок выше медианы (`SUSPICIOUS_DISCOUNT`) | **6** |

### По категориям FairPrice

| Категория (`code`) | Предложения (`offers`) | Семейства (`families`) | Кросс-магазинных совпадений | Мин. / Средн. / Макс. цена (UZS) |
|---|---:|---:|---:|---|
| `food` — Продукты питания | **6 948** | 6 867 | 24 | 990 / 55 058 / 2 664 950 |
| `electronics` — Техника | **11 844** | 10 535 | 361 | 2 000 / 3 598 000 / 185 000 000 |
| `medicine` — Здоровье и аптека | **5 928** | 5 671 | 42 | 500 / 225 673 / 39 100 000 |

### Основные источники (живые публичные каталоги и API)

- **Супермаркеты и продукты:** `Radius Market` (5 339), `Korzinka` (794 — официальный `catalog.korzinka.uz` + ShopUz), `Сырная лавка` (403), `Makro` (345 — официальный `api.makromarket.uz`), `Baraka Market` (55), `Havas` (12 — актуальные предложения недели с `havasfood.uz`).
- **Электроника и бытовая техника:** `Olcha.uz` (4 401 — официальный API v2), `Texnomart` (3 671 — официальный API), `Mediapark` (2 693 — Schema.org JSON-LD), `Idea.uz` (1 776 — официальный API v2).
- **Аптеки и лекарства:** `GoPharm` (4 589 — официальный API), `OsonApteka` (569 — поиск минимальных аптечных цен), а также **15 отдельных аптек Ташкента** из публичного партнёрского фида `ArzonApteka` (`Elmida Med №24`, `Kemzar Farm №352`, `Ulmex Farm Plus №353`, `Zarvin Dori`, `Dorvana Med Servis` и др.).

## Структура файлов

```text
FairPrice/
├── db/
│   ├── fairprice_master.sqlite          # Индексированная SQLite БД (stores, families, offers, metadata)
│   ├── fairprice_catalog.json           # Единый JSON в схеме FairPrice AI (meta, categories, stores, products)
│   ├── offers_all.jsonl                 # Потоковый NDJSON (24 720 строк — по 1 предложению на строку)
│   ├── cross_store_comparisons.json     # 427 товаров, найденных в 2+ магазинах, с расчётом экономии
│   ├── summary_stats.json               # Агрегированная статистика и примеры сравнений
│   ├── by_category/
│   │   ├── food.json                    # 6 948 предложений по продуктам
│   │   ├── electronics.json             # 11 844 предложений по технике
│   │   └── medicine.json                # 5 928 предложений по аптекам/лекарствам
│   └── seller_import_csv/               # 23 готовых CSV (nom,tur,soni,narx,foiz; <=490 строк) для /app/seller
├── raw/                                 # Сырые выгрузки по каждому источнику + fairprice_schema_reference.json
└── scripts/                             # Скрипты сбора (scrape_*.py) и сборки БД (build_fairprice_db.py)
```

## Быстрый старт

### Запрос к SQLite (Python)
```python
import sqlite3
conn = sqlite3.connect("db/fairprice_master.sqlite")
for row in conn.execute("""
    SELECT name_ru, stores_count, min_price, max_price, savings_pct, cheapest_store
    FROM families
    WHERE stores_count >= 2
    ORDER BY stores_count DESC, savings_pct DESC
    LIMIT 10
"""):
    print(row)
```

### Импорт прямо в живой Seller Portal (`https://fairprice-ai-json.onrender.com/app/seller`)
Любой файл из `db/seller_import_csv/` (например, `korzinka_fairprice_import.csv`, `texnomart_fairprice_import.csv`, `gopharm_fairprice_import.csv`) уже приведён к формату `nom,tur,soni,narx,foiz` и лимиту до 500 строк.

### Пересборка базы из свежих данных
```powershell
python scripts/scrape_radius.py
python scripts/scrape_korzinka.py
python scripts/scrape_makro.py
python scripts/scrape_shopuz.py
python scripts/scrape_havas.py
python scripts/scrape_texnomart.py
python scripts/scrape_mediapark.py
python scripts/scrape_idea.py
python scripts/scrape_olcha.py
python scripts/scrape_gopharm_api.py
python scripts/scrape_osonapteka.py
python scripts/scrape_arzonapteka_partners.py
python scripts/build_fairprice_db.py
```
