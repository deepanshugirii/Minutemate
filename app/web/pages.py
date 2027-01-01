from pathlib import Path

from fastapi import Request
from fastapi.templating import Jinja2Templates
from starlette.responses import RedirectResponse, Response

from app.auth import LOCAL_LOGIN

ROOT = Path(__file__).parent
templates = Jinja2Templates(directory=ROOT / "templates")


def page(request: Request, template: str, status: int = 200, **data) -> Response:
    login = request.app.state.login
    return templates.TemplateResponse(
        request=request,
        name=template + ".html",
        status_code=status,
        context={
            "simulation": bool(request.app.state.simulation),
            "host": request.session.get("host"),
            "csrf": request.session["csrf"],
            "provider": request.app.state.provider,
            "notice": request.session.pop("notice", None),
            "demo": LOCAL_LOGIN if login.demo else None,
            "username": login.name,
            **data,
        },
    )


def redirect(request: Request, url: str, message: str = "") -> Response:
    if message:
        request.session["notice"] = message
    return RedirectResponse(url, 303)


def field(request: Request, key: str, limit: int = 200, required: bool = True) -> str:
    value = request.state.form.get(key, "")
    if (
        not isinstance(value, str)
        or len(value) > limit
        or (required and not value.strip())
    ):
        raise ValueError("Invalid field")
    return value.strip()
