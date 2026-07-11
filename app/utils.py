"""
Shared helpers.

utcnow() replaces the deprecated datetime.utcnow() (Python 3.12+).
It returns a NAIVE datetime in UTC — same semantics as before — because
the DB columns are TIMESTAMP WITHOUT TIME ZONE and mixing aware/naive
datetimes would break comparisons.
"""

from datetime import datetime, timezone


def utcnow() -> datetime:
    """Current UTC time as a naive datetime (tzinfo stripped)."""
    return datetime.now(timezone.utc).replace(tzinfo=None)
