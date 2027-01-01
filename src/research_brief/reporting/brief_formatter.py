"""Renders the final brief, or the degraded response, as text."""

from research_brief.state.models import Brief, BriefSection, SectionStatus


def format_section(section: BriefSection) -> list[str]:
    if section.status == SectionStatus.AVAILABLE:
        marker = f"confidence {section.confidence:.2f}"
    else:
        marker = "UNAVAILABLE"
    return [
        f"## {section.title} [{section.worker.value}] ({marker})",
        section.content,
        "",
    ]


def format_brief(topic: str, brief: Brief) -> str:
    lines = [
        "=== Research brief ===",
        f"Topic: {topic}",
        f"Status: {brief.status.value}",
    ]
    if brief.summary:
        lines.append(f"Summary: {brief.summary}")
    if brief.failure_explanation:
        lines.append(f"What went wrong: {brief.failure_explanation}")
    lines.append("")

    for section in brief.sections:
        lines.extend(format_section(section))

    if brief.unavailable_sections:
        lines.append("Unavailable sections:")
        for title in brief.unavailable_sections:
            lines.append(f"  - {title}")
    return "\n".join(lines).rstrip()
