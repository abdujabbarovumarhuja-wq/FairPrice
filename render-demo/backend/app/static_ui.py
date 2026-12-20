from pathlib import Path
from fastapi.responses import RedirectResponse
from starlette.exceptions import HTTPException
from fastapi.staticfiles import StaticFiles

class SPAStaticFiles(StaticFiles):
    """Статика одностраничного приложения: неизвестный путь без расширения отдаёт index.html (клиентский роутер)."""

    async def get_response(self, path: str, scope):  # type: ignore[override]
        try:
            resp = await super().get_response(path, scope)
        except HTTPException as exc:
            if exc.status_code != 404 or "." in Path(path).name:
                raise
            return await super().get_response("index.html", scope)
        if resp.status_code == 404 and "." not in Path(path).name:
            return await super().get_response("index.html", scope)
        return resp


# Страницы платформ: frontend/consumer (фото + редирект на /app/), frontend/inspector/dist (/regulator/), Vite-приложение — /app/
_FRONTEND = Path(__file__).resolve().parents[2] / "frontend"
_DIST = _FRONTEND / "consumer-app" / "dist"
_INSPECTOR_DIST = _FRONTEND / "inspector" / "dist"


def mount_ui(app):
    if not all((folder/"index.html").is_file() for folder in (_DIST,_INSPECTOR_DIST)):
        raise RuntimeError("Both UI bundles are required")
    @app.get("/app")
    def buyer():
        return RedirectResponse("/app/")

    @app.get("/regulator")
    def inspector():
        return RedirectResponse("/regulator/")

    app.mount("/consumer/img", StaticFiles(directory=_FRONTEND/"consumer"/"img"), name="images")
    app.mount("/app", SPAStaticFiles(directory=_DIST,html=True),name="app")
    app.mount("/regulator", SPAStaticFiles(directory=_INSPECTOR_DIST,html=True),name="regulator")
    @app.get("/")
    @app.get("/consumer")
    @app.get("/consumer/")
    def home():
        return RedirectResponse("/app/",status_code=307)
