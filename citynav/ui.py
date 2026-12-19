"""Shared assets and request boundaries for the two local dashboards."""

from pathlib import Path

from aiohttp import web

LOCALES = Path(__file__).parent / "sim" / "i18n.mjs"


@web.middleware
async def same_origin(request: web.Request, handler):
    """Limit browser-initiated sessions and writes to the serving origin."""
    origin = request.headers.get("Origin")
    if origin and (request.method != "GET" or request.path == "/ws"):
        if origin != f"{request.scheme}://{request.host}":
            raise web.HTTPForbidden(text="Use the same origin as the Studio server.")
    return await handler(request)


async def locale_module(request: web.Request) -> web.Response:
    return web.FileResponse(LOCALES, headers={"Content-Type": "text/javascript"})


def mount_assets(app: web.Application, directory: Path) -> None:
    app.router.add_get("/i18n.mjs", locale_module)
    app.router.add_static("/studio-assets", directory)
