"""Проверка готовности дистрибутива перед запуском, без сети и записи файлов."""
from pathlib import Path
import re
from server import app, health, reports, demo, consumer, basket, retail, calculations

def check():
    root=Path(__file__).resolve().parent
    assert health()["ready"] and len(reports)==3
    for name in ["consumer-app", "inspector"]:
        folder=root/"frontend"/name/"dist"
        assets=re.findall(r'(?:src|href)="/(?:app|regulator)/([^"]+)"',(folder/"index.html").read_text())
        assert assets and all((folder/a).is_file() for a in assets), name
    assert len(demo.notices())==3 and len(demo.violations())==120
    assert demo.metrics() and consumer.family("sut")
    assert basket.plan_basket({"p0080":3,"p0122":2,"p0059":2,"p0120":4})["split"]["grand_total"]==229500
    assert sum(map(len,retail.inventory(retail.AS_OF).values()))==1544
    assert {r.path for r in app.routes if "POST" in (getattr(r,"methods",None) or ())} == calculations
    assert not any(f.name.startswith(".env") or f.suffix in {".db",".sqlite",".sqlite3",".pem",".key"}
                   for f in root.iterdir())
    print("Ready. UI assets, sample reports, calculations and read-only routes checked.")

if __name__ == "__main__":
    check()
