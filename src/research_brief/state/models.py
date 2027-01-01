"""Pydantic models for the data that flows between planner, workers and judge."""

from enum import Enum

from pydantic import BaseModel, Field


class WorkerName(str, Enum):
    GUARDIAN = "guardian"
    WEATHER = "weather"
    COUNTRIES = "countries"


class WorkerStatus(str, Enum):
    SUCCESS = "success"
    FAILED = "failed"
    EMPTY = "empty"


class SectionStatus(str, Enum):
    AVAILABLE = "available"
    UNAVAILABLE = "unavailable"


class BriefStatus(str, Enum):
    OK = "ok"
    # Some sections are unavailable, but at least one worker produced data.
    PARTIAL = "partial"
    # Nothing was synthesized: no worker produced usable data, or the judge
    # model failed. The brief explains which.
    DEGRADED = "degraded"


class SubQuestion(BaseModel):
    question: str = Field(min_length=1)
    worker: WorkerName
    # A full question is a poor search query, so the planner can supply keywords.
    search_terms: str | None = None


class WorkerTask(SubQuestion):
    """Everything one worker needs to run: its sub-question plus the place hints."""

    location: str | None = None
    country: str | None = None


MIN_SUB_QUESTIONS = 3
MAX_SUB_QUESTIONS = 5


class Plan(BaseModel):
    """Planner output. Bounds match the brief: 3 to 5 sub-questions."""

    sub_questions: list[SubQuestion] = Field(
        min_length=MIN_SUB_QUESTIONS, max_length=MAX_SUB_QUESTIONS
    )
    # Hints for the weather and countries workers; None when the topic has no place.
    location: str | None = None
    country: str | None = None


class LlmStepReport(BaseModel):
    """How a planner or judge step went, so a silent fallback is visible to the user."""

    model_name: str
    # False when code handled the step alone and the model was never asked.
    llm_called: bool = True
    used_fallback: bool = False
    fallback_reason: str | None = None
    duration_seconds: float = Field(default=0, ge=0)


class DataSupport(str, Enum):
    """The judge model's verdict on how well a section's data answers its question."""

    DIRECT = "direct"
    PARTIAL = "partial"
    NONE = "none"


class JudgedSection(BaseModel):
    """What the judge model writes about one section that has data."""

    section_number: int = Field(ge=1)
    answer: str = Field(min_length=1)
    # A three-way verdict rather than a number: measured on qwen2.5:3b, a
    # numeric confidence was just copied from the prompt's example.
    support: DataSupport


class JudgeOutput(BaseModel):
    """Judge model output. Sections come first so the summary is written after them."""

    sections: list[JudgedSection]
    summary: str = Field(min_length=1)


class WorkerResult(BaseModel):
    """Outcome of one worker. Failures are recorded here instead of raised."""

    worker: WorkerName
    question: str
    status: WorkerStatus
    trimmed_output: str = ""
    error_detail: str | None = None
    duration_seconds: float = Field(default=0, ge=0)


class BriefSection(BaseModel):
    title: str
    worker: WorkerName
    # For an unavailable section this holds the reason instead of an answer.
    content: str = ""
    status: SectionStatus = SectionStatus.AVAILABLE
    confidence: float = Field(default=0, ge=0, le=1)


class Brief(BaseModel):
    """Judge output, also used for the degraded response when workers fail."""

    status: BriefStatus
    summary: str = ""
    sections: list[BriefSection] = Field(default_factory=list)
    unavailable_sections: list[str] = Field(default_factory=list)
    failure_explanation: str | None = None
