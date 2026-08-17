"""
Tick engine — orchestrates one full tick cycle in order.

Cycle:
  1. Restock suppliers
  2. Company purchases (B2B)
  3. Customer market consumption (B2C)
  3 bis. Operating costs — optional rule, only on levy ticks
  4. Event triggering
  5. Expire outdated events
  6. Bankruptcy check (safety net for companies that skipped step 2)
  7. Spawn new entities (dynamic creation)
  8. Persist tick log
  9. Emit structured logs + metrics
"""

from sqlmodel import Session

from app.domain.entities.tick import Tick
from app.utils import utcnow
from app.persistence.repositories.event_repo import EventRepository
from app.persistence.repositories.tick_repo import TickRepository
from app.domain.optional_rules import HOOK_AFTER_SALES
from app.simulation.actions import (
    check_bankruptcies,
    process_company_purchases,
    process_customer_consumption,
    restock_suppliers,
    spawn_entities,
)
from app.simulation.rules import run_rules_at
from app.simulation.state import simulation_state


def run_tick(session: Session) -> Tick:
    """
    Execute one full tick and return the tick log.
    Called by the runner every tick_duration_seconds.
    """
    tick_number = simulation_state.increment_tick()
    run_id = simulation_state.current_run_id  # None before first Start
    started_at = utcnow()

    event_repo = EventRepository(session)
    tick_repo = TickRepository(session)

    # Load active events once at the start of the tick.
    # Events triggered in step 4 take effect on the NEXT tick.
    active_events = event_repo.get_active(run_id=run_id)

    # --- Step 1: Suppliers produce (limited capacity) ---
    restock_suppliers(session, active_events)

    # --- Step 2: Company purchases (B2B) ---
    b2b_count = process_company_purchases(session, tick_number, active_events, run_id=run_id)

    # --- Step 3: Customer consumption (B2C) ---
    b2c_count = process_customer_consumption(session, tick_number, active_events, run_id=run_id)

    # --- Step 3 bis: optional rules plugged in after the sales ---
    # The engine does not know which rules exist: it opens the hook and whatever
    # is registered there runs. Adding or removing a rule changes nothing here.
    rule_results = run_rules_at(HOOK_AFTER_SALES, session, tick_number, run_id=run_id)

    # --- Step 4: Trigger events ---
    from app.events.trigger import trigger_events
    events_triggered = trigger_events(session, tick_number, active_events, run_id=run_id)

    # --- Step 5: Expire outdated events (scoped to this run) ---
    event_repo.deactivate_expired(tick_number, run_id=run_id)

    # --- Step 6: Bankruptcy check (safety net) ---
    check_bankruptcies(session, tick_number, run_id=run_id)

    # --- Step 7: Spawn new entities (dynamic creation) ---
    spawn_entities(session, tick_number, run_id=run_id)

    # --- Step 8: Persist tick log ---
    from app.persistence.repositories.company_repo import CompanyRepository
    from app.persistence.repositories.supplier_repo import SupplierRepository
    company_repo = CompanyRepository(session)
    supplier_repo = SupplierRepository(session)

    # Loaded once, reused for the tick log AND the business snapshot below
    active_companies = company_repo.get_all(active_only=True)
    active_suppliers = supplier_repo.get_all(active_only=True)

    tick = tick_repo.save(Tick(
        id=0,
        tick_number=tick_number,
        started_at=started_at,
        ended_at=utcnow(),
        active_companies=len(active_companies),
        active_suppliers=len(active_suppliers),
        b2b_transactions=b2b_count,
        b2c_transactions=b2c_count,
        events_triggered=events_triggered,
    ), run_id=run_id)

    # --- Step 9: Metrics + structured logs ---
    from app.observability.metrics import metrics
    metrics.record_tick(b2b_count, b2c_count, events_triggered)
    metrics.set_active_entities(tick.active_companies, tick.active_suppliers)

    duration_ms = round((tick.ended_at - tick.started_at).total_seconds() * 1000, 1)

    # Business snapshot — taken between two ticks, so the picture is coherent
    from app.observability.snapshot import capture_business_snapshot
    capture_business_snapshot(
        session,
        companies=active_companies,
        suppliers=active_suppliers,
        tick_duration_ms=duration_ms,
        run_id=run_id,
    )

    from app.logging.business_log import log_event
    log_event(
        session, tick_number, "info",
        f"Tick {tick_number} — {b2b_count} achats fournisseurs, "
        f"{b2c_count} ventes clients"
        + (f", {events_triggered} événement(s)" if events_triggered else ""),
        run_id=run_id,
        b2b=b2b_count,
        b2c=b2c_count,
        events=events_triggered,
        optional_rules=rule_results or None,
        active_companies=tick.active_companies,
        duration_ms=duration_ms,
    )

    return tick
