"""Run the FastAPI backend."""
from __future__ import annotations

import uvicorn

from backend.config import settings

if __name__ == "__main__":
    print("=" * 72)
    print("Мониторинг конкурентов - AI ассистент")
    print("=" * 72)
    print(f"Web UI:        http://localhost:{settings.api_port}")
    print(f"Swagger docs:  http://localhost:{settings.api_port}/docs")
    print(f"ProxyAPI key:  {'configured' if settings.proxy_api_key else 'NOT CONFIGURED'}")
    print("=" * 72)
    uvicorn.run(
        "backend.main:app",
        host=settings.api_host,
        port=settings.api_port,
        reload=True,
        log_level="info",
    )
