"""HTTP client used by the PyQt6 desktop app."""
from __future__ import annotations

import mimetypes
from pathlib import Path

import requests


class APIClient:
    def __init__(self, base_url: str = "http://127.0.0.1:8000") -> None:
        self.base_url = base_url.rstrip("/")
        self.timeout = 180

    def health(self) -> bool:
        try:
            return requests.get(f"{self.base_url}/health", timeout=5).ok
        except requests.RequestException:
            return False

    def analyze_text(self, text: str) -> dict:
        return self._request("POST", "/analyze_text", json={"text": text})

    def analyze_image(self, file_path: str) -> dict:
        path = Path(file_path)
        mime_type = mimetypes.guess_type(path.name)[0] or "image/jpeg"
        with path.open("rb") as file:
            return self._request("POST", "/analyze_image", files={"file": (path.name, file, mime_type)})

    def parse_demo(self, url: str) -> dict:
        return self._request("POST", "/parse_demo", json={"url": url})

    def history(self) -> dict:
        return self._request("GET", "/history")

    def clear_history(self) -> dict:
        return self._request("DELETE", "/history")

    def _request(self, method: str, endpoint: str, **kwargs) -> dict:
        try:
            response = requests.request(
                method,
                f"{self.base_url}{endpoint}",
                timeout=self.timeout,
                **kwargs,
            )
            response.raise_for_status()
            return response.json()
        except requests.ConnectionError:
            return {"success": False, "error": "Backend недоступен. Запустите `python run.py`."}
        except requests.Timeout:
            return {"success": False, "error": "Превышено время ожидания ответа."}
        except Exception as exc:
            return {"success": False, "error": str(exc)}


api_client = APIClient()
