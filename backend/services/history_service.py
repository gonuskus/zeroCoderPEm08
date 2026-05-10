"""Simple file-backed request history service."""
from __future__ import annotations

import json
import logging
import uuid
from datetime import datetime
from pathlib import Path

from backend.config import settings
from backend.models.schemas import HistoryItem

logger = logging.getLogger("competitor_monitor.history")


class HistoryService:
    """Store the last N user requests in a JSON file."""

    def __init__(self) -> None:
        self.history_file = Path(settings.history_file)
        self.max_items = settings.max_history_items
        logger.info("History service init: file=%s max_items=%s", self.history_file, self.max_items)
        self._ensure_file_exists()

    def _ensure_file_exists(self) -> None:
        if not self.history_file.exists():
            logger.info("Creating history file: %s", self.history_file)
            self.history_file.write_text("[]", encoding="utf-8")

    def _load_history(self) -> list[dict]:
        try:
            history = json.loads(self.history_file.read_text(encoding="utf-8"))
            logger.debug("Loaded %s history items", len(history))
            return history
        except (json.JSONDecodeError, FileNotFoundError) as exc:
            logger.warning("Could not load history: %s", exc)
            return []

    def _save_history(self, history: list[dict]) -> None:
        self.history_file.write_text(
            json.dumps(history, ensure_ascii=False, indent=2, default=str),
            encoding="utf-8",
        )
        logger.debug("Saved %s history items", len(history))

    def add_entry(self, request_type: str, request_summary: str, response_summary: str) -> HistoryItem:
        logger.info("Adding history entry: type=%s request=%s", request_type, request_summary[:80])
        history = self._load_history()
        item = {
            "id": str(uuid.uuid4()),
            "timestamp": datetime.now().isoformat(),
            "request_type": request_type,
            "request_summary": request_summary[:200],
            "response_summary": response_summary[:500],
        }
        history.insert(0, item)
        history = history[: self.max_items]
        self._save_history(history)
        return HistoryItem(**item)

    def get_history(self) -> list[HistoryItem]:
        history = [HistoryItem(**item) for item in self._load_history()]
        logger.info("Returning history: %s items", len(history))
        return history

    def clear_history(self) -> None:
        logger.info("Clearing history")
        self._save_history([])


history_service = HistoryService()
