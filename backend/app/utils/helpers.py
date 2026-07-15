"""
Utility functions for common operations.
"""

from __future__ import annotations

import re
import uuid
from datetime import datetime, timezone
from typing import Any


def parse_iso_date(date_str: str | None) -> datetime | None:
    """Parse ISO 8601 date string to datetime."""
    if not date_str:
        return None
    try:
        from dateutil.parser import parse
        return parse(date_str).replace(tzinfo=timezone.utc)
    except Exception:
        return None


def sanitize_filename(filename: str) -> str:
    """Remove unsafe characters from filename."""
    return re.sub(r'[<>:"/\\|?*]', "_", filename)


def generate_idempotency_key(*args: Any) -> str:
    """Generate idempotency key from arguments."""
    import hashlib
    content = "|".join(str(a) for a in args)
    return hashlib.sha256(content.encode()).hexdigest()
