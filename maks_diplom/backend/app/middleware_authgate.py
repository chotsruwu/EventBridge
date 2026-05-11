"""Неавторизованный пользователь (нет валидного JWT) при открытии HTML-страниц видит только /register и /login."""

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import RedirectResponse, Response

from app.config import settings
from app.jwt_auth import is_valid_token_string, token_from_request

PUBLIC_HTML_PATHS = frozenset({"/register", "/login", "/favicon.ico"})
DEBUG_HTML_PATHS = frozenset({"/docs", "/redoc", "/openapi.json"})


class AuthGateMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        path = request.url.path

        if path.startswith("/static/") or path.startswith("/api/"):
            return await call_next(request)

        if request.method != "GET":
            return await call_next(request)

        if path in PUBLIC_HTML_PATHS or path.startswith("/register/"):
            return await call_next(request)
        if settings.debug and path in DEBUG_HTML_PATHS:
            return await call_next(request)

        raw = token_from_request(request)
        if is_valid_token_string(raw):
            return await call_next(request)

        return RedirectResponse(url="/register", status_code=302)
