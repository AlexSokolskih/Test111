import secrets
from typing import Annotated

from fastapi import Depends, Header, HTTPException, Request

from app.config import Settings


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def require_admin(
    x_admin_key: Annotated[str | None, Header()] = None,
    settings: Settings = Depends(get_settings),
) -> None:
    if x_admin_key is None or not secrets.compare_digest(
        x_admin_key.encode(),
        settings.admin_api_key.encode(),
    ):
        raise HTTPException(status_code=401, detail="Нужен заголовок X-Admin-Key")
