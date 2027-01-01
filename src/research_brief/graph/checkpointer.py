"""Creates the SQLite checkpointer that saves graph state after every step."""

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

from langgraph.checkpoint.serde.jsonplus import JsonPlusSerializer
from langgraph.checkpoint.sqlite import SqliteSaver

from research_brief.state import models

# Every type that can appear in saved state. LangGraph restores only the
# types listed here as real objects; any other comes back as a plain
# dictionary. A new state model must be added here too (the resume test
# fails if one is missing).
CHECKPOINTED_TYPES = [
    models.WorkerName,
    models.WorkerStatus,
    models.SectionStatus,
    models.BriefStatus,
    models.SubQuestion,
    models.WorkerTask,
    models.Plan,
    models.LlmStepReport,
    models.WorkerResult,
    models.BriefSection,
    models.Brief,
]


def build_serializer() -> JsonPlusSerializer:
    allowed_types = [
        (checkpointed_type.__module__, checkpointed_type.__name__)
        for checkpointed_type in CHECKPOINTED_TYPES
    ]
    return JsonPlusSerializer(allowed_msgpack_modules=allowed_types)


def checkpoint_database_exists(database_path: str) -> bool:
    return Path(database_path).is_file()


@contextmanager
def open_checkpointer(database_path: str) -> Iterator[SqliteSaver]:
    """Open the checkpoint database, creating its folder and file when missing."""
    database_file = Path(database_path)
    database_file.parent.mkdir(parents=True, exist_ok=True)
    # Workers run in parallel threads and each saves its result, so the
    # connection must be usable from more than the thread that opened it.
    connection = sqlite3.connect(database_file, check_same_thread=False)
    try:
        yield SqliteSaver(connection, serde=build_serializer())
    finally:
        connection.close()
