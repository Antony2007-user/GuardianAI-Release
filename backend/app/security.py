
"""
GuardianAI Security Middleware
Version: 1.0.0

Security controls for the local-first MVP:
- Trusted host validation
- Browser origin validation
- Cross-site request protection
- Request size restrictions
- API rate limiting
- Security response headers
"""

import time
from collections import deque
from threading import Lock

from starlette.responses import JSONResponse


ALLOWED_HOSTS = {
    "127.0.0.1:8000",
    "localhost:8000",
}

ALLOWED_ORIGINS = {
    "http://127.0.0.1:8000",
    "http://localhost:8000",
}

MIB = 1024 * 1024

MAX_IMAGE_REQUEST = 17 * MIB
MAX_VIDEO_REQUEST = 52 * MIB
MAX_OTHER_REQUEST = 1 * MIB

RATE_LIMIT = 120
RATE_WINDOW = 60

CSP = (
    "default-src 'self'; "
    "script-src 'self'; "
    "style-src 'self' 'unsafe-inline'; "
    "img-src 'self' data: blob:; "
    "font-src 'self' data:; "
    "connect-src 'self'; "
    "media-src 'self' blob:; "
    "object-src 'none'; "
    "frame-ancestors 'none'; "
    "base-uri 'self'; "
    "form-action 'self'"
)

SECURITY_HEADERS = {
    "content-security-policy": CSP,
    "x-content-type-options": "nosniff",
    "x-frame-options": "DENY",
    "referrer-policy": "no-referrer",
    "permissions-policy": (
        "camera=(), microphone=(), "
        "geolocation=()"
    ),
    "cache-control": "no-store",
    "cross-origin-resource-policy": "same-origin",
}


class GuardianSecurityMiddleware:

    def __init__(self, app):

        self.app = app

        self.request_times = deque()
        self.rate_lock = Lock()

    def rate_allowed(self):

        now = time.monotonic()

        with self.rate_lock:

            while self.request_times:

                oldest = self.request_times[0]

                if now - oldest < RATE_WINDOW:
                    break

                self.request_times.popleft()

            if len(self.request_times) >= RATE_LIMIT:
                return False

            self.request_times.append(now)

            return True

    @staticmethod
    def get_request_limit(path):

        if path in {
            "/api/video/register",
            "/api/video/compare",
        }:
            return MAX_VIDEO_REQUEST

        if path in {
            "/api/assets/register",
            "/api/detection/compare",
            "/api/evidence/preserve",
            "/api/ai/search",
        }:
            return MAX_IMAGE_REQUEST

        return MAX_OTHER_REQUEST

    async def __call__(self, scope, receive, send):

        if scope["type"] != "http":

            await self.app(scope, receive, send)
            return

        path = scope.get("path", "/")
        method = scope.get("method", "GET")

        raw_headers = scope.get("headers", [])

        headers = {
            key.decode("latin-1").lower():
            value.decode("latin-1")
            for key, value in raw_headers
        }

        async def secure_send(message):

            if message["type"] == "http.response.start":

                response_headers = dict(
                    SECURITY_HEADERS
                )

                # Swagger UI uses external scripts.
                # Keep the strict dashboard CSP separate
                # from the developer documentation.

                if path in {"/docs", "/redoc"}:

                    response_headers[
                        "content-security-policy"
                    ] = (
                        "default-src 'self'; "
                        "script-src 'self' "
                        "'unsafe-inline' "
                        "https://cdn.jsdelivr.net; "
                        "style-src 'self' "
                        "'unsafe-inline' "
                        "https://cdn.jsdelivr.net; "
                        "img-src 'self' data: "
                        "https://fastapi.tiangolo.com; "
                        "connect-src 'self'; "
                        "object-src 'none'; "
                        "frame-ancestors 'none'; "
                        "base-uri 'self'"
                    )

                existing = list(
                    message.get("headers", [])
                )

                for name, value in response_headers.items():

                    encoded_name = name.encode("latin-1")

                    existing = [
                        (key, val)
                        for key, val in existing
                        if key.lower() != encoded_name
                    ]

                    existing.append(
                        (
                            encoded_name,
                            value.encode("latin-1")
                        )
                    )

                message["headers"] = existing

            await send(message)

        async def reject(status_code, detail):

            response = JSONResponse(
                status_code=status_code,
                content={
                    "status": "error",
                    "detail": detail,
                },
            )

            if status_code == 429:
                response.headers["Retry-After"] = "60"

            await response(
                scope,
                receive,
                secure_send
            )

        # 1. Trusted host validation

        host_headers = [
            value
            for key, value in raw_headers
            if key.lower() == b"host"
        ]

        host = headers.get("host", "").lower()

        if (
            len(host_headers) != 1
            or host not in ALLOWED_HOSTS
        ):

            await reject(
                400,
                "Untrusted host rejected"
            )
            return

        # 2. Origin validation

        origin = headers.get("origin")

        if origin is not None:

            if (
                origin not in ALLOWED_ORIGINS
                or origin != f"http://{host}"
            ):

                await reject(
                    403,
                    "Untrusted origin rejected"
                )
                return

        # 3. Browser cross-site request protection

        if path.startswith("/api/"):

            fetch_site = headers.get(
                "sec-fetch-site",
                ""
            )

            if fetch_site in {
                "cross-site",
                "same-site",
            }:

                await reject(
                    403,
                    "Cross-site API request rejected"
                )
                return

        # 4. Request size restrictions
        # Require a declared body length for uploads.
        # Chunked request bodies are not supported.

        if method in {"POST", "PUT", "PATCH", "DELETE"}:

            if "transfer-encoding" in headers:

                await reject(
                    411,
                    "Chunked request bodies are not supported"
                )
                return

            lengths = [
                value
                for key, value in raw_headers
                if key.lower() == b"content-length"
            ]

            if len(lengths) > 1:

                await reject(
                    400,
                    "Duplicate Content-Length"
                )
                return

            content_length = headers.get(
                "content-length"
            )

            if content_length is None:

                await reject(
                    411,
                    "Content-Length required"
                )
                return

            try:

                size = int(content_length)

                if size < 0:
                    raise ValueError

            except ValueError:

                await reject(
                    400,
                    "Invalid Content-Length"
                )
                return

            if size > self.get_request_limit(path):

                await reject(
                    413,
                    "Request body exceeds allowed size"
                )
                return

        # 5. Global local API rate limit

        if path.startswith("/api/"):

            if not self.rate_allowed():

                await reject(
                    429,
                    "API rate limit exceeded"
                )
                return

        # 6. Process request and attach security headers

        await self.app(
            scope,
            receive,
            secure_send
        )
