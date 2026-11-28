import os
from dataclasses import dataclass


@dataclass(frozen=True)
class Settings:
    database_url: str
    admin_api_key: str
    cors_origins: str
    delivery_fee: int
    free_delivery_from: int


def load_settings(
    database_url: str | None = None,
    admin_api_key: str | None = None,
) -> Settings:
    return Settings(
        database_url=database_url or os.getenv("DATABASE_URL", "sqlite:///./pizzeria.db"),
        admin_api_key=admin_api_key or os.getenv("ADMIN_API_KEY", "dev-admin-key"),
        cors_origins=os.getenv("CORS_ORIGINS", "*"),
        delivery_fee=int(os.getenv("DELIVERY_FEE", "300")),
        free_delivery_from=int(os.getenv("FREE_DELIVERY_FROM", "1500")),
    )
