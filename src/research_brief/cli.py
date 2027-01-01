"""Command line entry point: parses arguments and starts or resumes a run."""

import argparse
import sys

from research_brief.config import SettingsError, load_settings
from research_brief.reporting.console import (
    EXIT_INTERRUPTED,
    EXIT_OK,
    EXIT_PIPELINE_ERROR,
    EXIT_USAGE_ERROR,
    allow_any_character_in_output,
    print_error,
    print_warning,
)
from research_brief.run_commands import resume_saved_run, start_new_run
from research_brief.tracing import configure_tracing

# Re-exported so callers and tests can read exit codes from the entry point.
__all__ = [
    "EXIT_INTERRUPTED",
    "EXIT_OK",
    "EXIT_PIPELINE_ERROR",
    "EXIT_USAGE_ERROR",
    "main",
]


def build_argument_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="research-brief",
        description="Produce a research brief on a topic using local LLM agents.",
    )
    parser.add_argument(
        "topic", nargs="?", help="The research topic, in quotes. Not used with --resume."
    )
    parser.add_argument(
        "--resume",
        metavar="RUN_ID",
        help="Continue a saved run from its last checkpoint instead of starting a new one.",
    )
    parser.add_argument(
        "--location",
        help="City or place for the weather worker, for example Valencia.",
    )
    parser.add_argument(
        "--country",
        help="Country for the country-facts worker, for example Spain.",
    )
    parser.add_argument(
        "--verbose",
        action="store_true",
        help="Also print the plan and each worker's status, timing and error.",
    )
    return parser


def find_usage_problem(arguments: argparse.Namespace) -> str | None:
    topic = (arguments.topic or "").strip()
    if arguments.resume is not None:
        if topic:
            return "Give either a topic or --resume, not both."
        if not arguments.resume.strip():
            return "The run id after --resume is empty."
        return None
    if not topic:
        return 'The topic is empty. Example: research-brief "Flooding in Valencia"'
    return None


def main(argument_list: list[str] | None = None) -> int:
    arguments = build_argument_parser().parse_args(argument_list)
    allow_any_character_in_output()

    usage_problem = find_usage_problem(arguments)
    if usage_problem is not None:
        print_error(usage_problem)
        return EXIT_USAGE_ERROR

    try:
        settings = load_settings()
    except SettingsError as settings_error:
        print_error(str(settings_error))
        return EXIT_USAGE_ERROR

    tracing_warning = configure_tracing(settings)
    if tracing_warning is not None:
        print_warning(tracing_warning)

    if arguments.resume is not None:
        return resume_saved_run(arguments.resume.strip(), settings, arguments.verbose)
    return start_new_run(
        arguments.topic.strip(),
        settings,
        arguments.location,
        arguments.country,
        arguments.verbose,
    )


if __name__ == "__main__":
    sys.exit(main())
