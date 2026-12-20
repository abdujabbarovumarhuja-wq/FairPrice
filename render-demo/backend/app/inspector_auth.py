"""Публичная витрина без административных методов. Авторизация не требуется."""
from fastapi import Response

def require_inspector_auth(response: Response):
    response.headers["Cache-Control"] = "no-store"
    return "demo"
