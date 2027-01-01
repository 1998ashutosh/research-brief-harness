"""Exit codes and message helpers shared by the command line modules."""

import sys

EXIT_OK = 0
EXIT_PIPELINE_ERROR = 1
EXIT_USAGE_ERROR = 2
# The conventional exit code for a program stopped with Ctrl+C.
EXIT_INTERRUPTED = 130


def print_error(message: str) -> None:
    print(f"Error: {message}", file=sys.stderr)


def print_warning(message: str) -> None:
    print(f"Warning: {message}", file=sys.stderr)


def allow_any_character_in_output() -> None:
    # API text can contain characters an older Windows console cannot show.
    # Replacing them with "?" is better than crashing while printing a brief.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="replace")
