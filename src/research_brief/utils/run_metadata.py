"""Run id and timestamp helpers."""

import uuid
from datetime import datetime

RANDOM_SUFFIX_LENGTH = 6


def create_run_id() -> str:
    """Return an id such as 20261231-202308-a1b2c3.

    The time makes ids sortable and recognisable; the random part keeps two
    runs started in the same second apart.
    """
    time_part = datetime.now().strftime("%Y%m%d-%H%M%S")
    random_part = uuid.uuid4().hex[:RANDOM_SUFFIX_LENGTH]
    return f"{time_part}-{random_part}"


def current_timestamp() -> str:
    """Local time with its UTC offset, to the second."""
    return datetime.now().astimezone().isoformat(timespec="seconds")
