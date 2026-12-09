"""Entry point: `python -m app` starts the service."""

import uvicorn

from app.config import get_settings


def main() -> None:
    """Run the ASGI server using environment configuration."""
    settings = get_settings()
    uvicorn.run(
        "app.main:create_app",
        factory=True,
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.app_reload,
        log_level=settings.log_level,
    )


if __name__ == "__main__":
    main()
