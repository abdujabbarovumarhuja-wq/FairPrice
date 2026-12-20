"""Публичная демонстрация FairPrice. Один процесс, неизменяемые данные, без внешних сервисов."""
import os
os.environ["OPENBLAS_NUM_THREADS"] = os.environ["OMP_NUM_THREADS"] = "1"

import asyncio
import json
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, JSONResponse
from fastapi.middleware.gzip import GZipMiddleware
from backend.app import assistant, basket, consumer, demo, kitchen, retail, seller, weekly, static_ui

app = FastAPI(title="FairPrice • demo", openapi_url=None, docs_url=None, redoc_url=None)
app.add_middleware(GZipMiddleware, minimum_size=1000)
calculations = frozenset((
    "/consumer/assistant", "/consumer/basket/plan", "/consumer/kitchen/plan",
    "/consumer/kitchen/tashkent/plan", "/consumer/kitchen/tashkent/week", "/seller/discount-check",
))
for module in (assistant, basket, consumer, demo, kitchen, seller, weekly):
    for route in module.router.routes:
        if route.methods == {"GET"} or (route.methods == {"POST"} and route.path in calculations):
            app.router.routes.append(route)
        else:
            raise RuntimeError("Unexpected endpoint " + route.path)

# Демо начинается из трёх подготовленных записей. Решения хранятся в браузере.
samples = Path(__file__).resolve().parent/"demodata"/"complaints"
reports = json.loads((samples/"reports.json").read_text("utf-8"))
images = {entry["report"]["id"]: samples/entry["file"] for entry in reports}
if (len(reports) != 3 or set(images.values()) != {samples/f for f in ("eggs.png","bread.png","milk.png")}
        or not all(f.is_file() for f in images.values())
        or any(r["report"].get("demo") is not True or not r["report"]["store"].startswith("ДЕМО · ") for r in reports)):
    raise RuntimeError("Invalid sample data")

@app.get("/inspector/complaints")
def inbox():
    return {"items":[record["report"] for record in reports]}

@app.get("/inspector/complaints/{id}/photos/{index}")
def photo(id: str, index: int):
    if index != 1 or id not in images:
        raise HTTPException(404)
    return FileResponse(images[id], media_type="image/png",headers={"Cache-Control":"public, max-age=86400"})

@app.get("/consumer/violations")
def register():
    # Общее состояние никогда не меняется.
    return {"items":[]}

# При ограниченной памяти одновременно рассчитываем одно меню.
busy = asyncio.Semaphore(1)

@app.middleware("http")
async def demo_only(request, call_next):
    path = request.url.path
    if request.method not in {"GET","HEAD"}:
        if request.method != "POST" or path not in calculations:
            return JSONResponse({"detail":"Read-only demo"}, status_code=403)
        size = request.headers.get("content-length","")
        if not size.isdecimal() or len(size) > 6 or int(size) > 32768:
            return JSONResponse({"detail":"Body limit"}, status_code=413)
        if request.headers.get("content-type","").split(";")[0].strip().lower() != "application/json":
            return JSONResponse({"detail":"JSON only"},status_code=415)
    if path == "/consumer/kitchen/tashkent/week":
        async with busy:
            response = await call_next(request)
    else:
        response = await call_next(request)
    response.headers.update({
        "X-Content-Type-Options":"nosniff", "X-Frame-Options":"DENY",
        "Referrer-Policy":"no-referrer", "X-Robots-Tag":"noindex, nofollow",
        "Permissions-Policy":"geolocation=(self), microphone=(), camera=()",
        "Content-Security-Policy":("default-src 'self'; base-uri 'none'; frame-ancestors 'none'; "
            "connect-src 'self'; form-action 'self'; img-src 'self' data: blob:; "
            "font-src 'self' data:; style-src 'self' 'unsafe-inline'; object-src 'none'"),
    })
    if response.headers.get("content-type","").startswith(("text/html","application/json")):
        response.headers["Cache-Control"]="no-store"
    return response

static_ui.mount_ui(app)
catalog = demo.D()
consumer.categories()
consumer.search(limit=1)
if not (catalog.get("source") == "demo" and len(catalog.get("products",[]))==420 and retail.inventory(retail.AS_OF)):
    raise RuntimeError("Incomplete demo catalog")

@app.get("/health")
def health():
    return {"ok":True, "ready":True, "source":"demo", "products":len(catalog["products"]),
            "complaints":len(reports), "archive_as_of":retail.AS_OF}

