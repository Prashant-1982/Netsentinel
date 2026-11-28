"""
Central time helper.

SQLite has no native timezone-aware datetime type - SQLAlchemy stores
whatever we give it as a naive string and hands back a naive datetime on
read. If part of the app creates timezone-AWARE datetimes
(datetime.now(timezone.utc)) while values already in the database are
naive, any Python-side arithmetic between the two raises
"can't subtract offset-naive and offset-aware datetimes" - which is
exactly what caused the Analytics page's 500 error.

The fix: use naive datetimes everywhere, understood by convention to
always be UTC. This function is the single place that decides that.
"""
from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current UTC time as a naive datetime, for consistent storage/comparison with SQLite."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
