"""
Simulation runner — asyncio background loop.

Runs run_tick() every tick_duration_seconds while status is RUNNING.
Started and stopped via the API.

Start behaviour:
  - Creates a new SimulationRun record in the DB
  - Sets simulation_state.current_run_id so all tick data is tagged to this run

Stop behaviour:
  - Closes the SimulationRun (sets stopped_at, tick_count)
  - Deactivates all active events for this run (prevents bleed-through)
  - Resets entity state (seed companies/suppliers restored, dynamic ones deleted)
  - Historical data (transactions, events, tick logs, logs) is PRESERVED in the DB
"""

import asyncio

from sqlmodel import Session

from app.config.settings import settings
from app.domain.enums import SimulationStatus
from app.persistence.database import get_session
from app.simulation.engine import run_tick
from app.simulation.state import simulation_state

_runner_task: asyncio.Task | None = None


async def _loop() -> None:
    """Inner loop — executes ticks until stopped or paused."""
    from app.logging.setup import get_tech_logger
    log = get_tech_logger()

    while True:
        if simulation_state.status == SimulationStatus.RUNNING:
            with next(get_session()) as session:
                try:
                    run_tick(session)
                except Exception as exc:
                    log.error("tradesim.tick.error", error=str(exc), exc_info=True)
        elif simulation_state.status == SimulationStatus.STOPPED:
            break

        await asyncio.sleep(settings.tick_duration_seconds)


def start_runner(session: Session) -> None:
    """
    Start the background simulation loop.
    Creates a new SimulationRun in the DB and tags all tick data to it.
    """
    from app.logging.setup import get_tech_logger
    from app.persistence.repositories.simulation_run_repo import SimulationRunRepository
    global _runner_task

    # Create a new run record — all tick data will be linked to it
    run = SimulationRunRepository(session).create()
    simulation_state.current_run_id = run.id

    simulation_state.start()
    get_tech_logger().info("tradesim.runner.started", run_id=run.id)

    if _runner_task is None or _runner_task.done():
        loop = asyncio.get_running_loop()
        _runner_task = loop.create_task(_loop())


def pause_runner() -> None:
    """Pause the simulation — loop keeps running but skips ticks."""
    from app.logging.setup import get_tech_logger
    simulation_state.pause()
    get_tech_logger().info("tradesim.runner.paused")


def resume_runner() -> None:
    """Resume after a pause."""
    from app.logging.setup import get_tech_logger
    simulation_state.resume()
    get_tech_logger().info("tradesim.runner.resumed")


def stop_runner(session: Session) -> None:
    """
    Stop the simulation and preserve its history.

    - Closes the SimulationRun record (sets stopped_at, tick_count)
    - Deactivates all active events for this run (no bleed-through to next run)
    - Resets companies and suppliers to exact seed state
    - Clears in-memory metrics and name generator
    - Historical tables are NOT deleted — data stays for analysis
    """
    from app.logging.setup import get_tech_logger
    from app.persistence.repositories.event_repo import EventRepository
    from app.persistence.repositories.simulation_run_repo import SimulationRunRepository
    from app.persistence.seed import reset_entities
    from app.simulation.name_generator import reset_used_names

    log = get_tech_logger()
    run_id = simulation_state.current_run_id

    # Close the SimulationRun record
    if run_id is not None:
        SimulationRunRepository(session).close(
            run_id=run_id,
            tick_count=simulation_state.current_tick,
        )
        # Deactivate all still-active events for this run
        deactivated = EventRepository(session).deactivate_all_for_run(run_id)
        log.info("tradesim.runner.stopped", run_id=run_id, events_deactivated=deactivated)

    # Reset runtime state (clears current_run_id)
    simulation_state.stop()

    # Restore entity state to seed values (deletes dynamic companies/suppliers)
    reset_entities(session)

    # Reset in-memory counters and name pool
    from app.observability.metrics import metrics
    metrics.reset()
    reset_used_names()

    # Cancel the background asyncio task
    global _runner_task
    if _runner_task and not _runner_task.done():
        _runner_task.cancel()
        _runner_task = None
