"""Maps worker names to worker functions.

To add a worker: write its client and worker files, add a WorkerName, and
add one line here. The graph builds its nodes from this table.
"""

from collections.abc import Callable

from research_brief.config import Settings
from research_brief.state.models import WorkerName, WorkerResult, WorkerTask
from research_brief.workers.countries_worker import run_countries_worker
from research_brief.workers.guardian_worker import run_guardian_worker
from research_brief.workers.weather_worker import run_weather_worker

WorkerFunction = Callable[[WorkerTask, Settings], WorkerResult]

WORKER_FUNCTIONS: dict[WorkerName, WorkerFunction] = {
    WorkerName.GUARDIAN: run_guardian_worker,
    WorkerName.WEATHER: run_weather_worker,
    WorkerName.COUNTRIES: run_countries_worker,
}
