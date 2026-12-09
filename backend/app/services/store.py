"""Thread-safe holder for the latest reconciliation snapshot."""

import logging
from threading import Lock

from app.config import Settings
from app.services.loaders import SourceLoadError
from app.services.reconciler import ReconciliationResult, reconcile

logger = logging.getLogger(__name__)


class DataNotReadyError(RuntimeError):
    """Raised when no successful sync has completed yet."""


class MeetingStore:
    """Keeps the most recent successful sync and its last error."""

    def __init__(self, settings: Settings) -> None:
        self._settings = settings
        self._lock = Lock()
        self._result: ReconciliationResult | None = None
        self._last_error: str | None = None

    @property
    def last_error(self) -> str | None:
        """Message from the most recent failed sync, if any."""
        return self._last_error

    @property
    def result(self) -> ReconciliationResult | None:
        """The latest successful snapshot, if any."""
        return self._result

    def require(self) -> ReconciliationResult:
        """Return the snapshot or raise if none is available."""
        if self._result is None:
            raise DataNotReadyError(
                self._last_error or "Data has not been synced yet."
            )
        return self._result

    def sync(self) -> ReconciliationResult:
        """Re-run ingestion; keep the previous snapshot on failure."""
        with self._lock:
            try:
                result = reconcile(self._settings)
            except SourceLoadError as exc:
                self._last_error = str(exc)
                logger.error("Sync failed: %s", exc)
                raise
            self._result = result
            self._last_error = None
            return result
