from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.domain.enums import SimulationStatus
from app.persistence.database import get_session
from app.simulation.runner import pause_runner, resume_runner, start_runner, stop_runner
from app.simulation.state import simulation_state

router = APIRouter(prefix="/simulation", tags=["simulation"])


@router.post("/start")
async def start(session: Session = Depends(get_session)):
    if simulation_state.status == SimulationStatus.RUNNING:
        raise HTTPException(status_code=409, detail="Simulation already running")
    if simulation_state.status == SimulationStatus.PAUSED:
        raise HTTPException(
            status_code=409,
            detail="Simulation is paused — use resume to continue or stop to end the run",
        )
    start_runner(session)
    return {
        "status": simulation_state.status.value,
        "tick": simulation_state.current_tick,
        "run_id": simulation_state.current_run_id,
    }


@router.post("/pause")
async def pause():
    if simulation_state.status != SimulationStatus.RUNNING:
        raise HTTPException(status_code=409, detail="Simulation is not running")
    pause_runner()
    return {"status": simulation_state.status.value}


@router.post("/resume")
async def resume():
    if simulation_state.status != SimulationStatus.PAUSED:
        raise HTTPException(status_code=409, detail="Simulation is not paused")
    resume_runner()
    return {"status": simulation_state.status.value}


@router.post("/stop")
async def stop(session: Session = Depends(get_session)):
    if simulation_state.status == SimulationStatus.IDLE:
        raise HTTPException(status_code=409, detail="Simulation has not started")
    stop_runner(session)
    return {"status": simulation_state.status.value}
