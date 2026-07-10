from dataclasses import dataclass
from datetime import datetime


@dataclass
class Tick:
    id: int
    tick_number: int
    started_at: datetime
    ended_at: datetime
    active_companies: int
    active_suppliers: int
    b2b_transactions: int      # Supplier → Company this tick
    b2c_transactions: int      # Company → Customer market this tick
    events_triggered: int
    run_id: int = 0            # References simulation_runs.id — 0 for legacy records

    @property
    def total_transactions(self) -> int:
        return self.b2b_transactions + self.b2c_transactions

    def __repr__(self) -> str:
        return (
            f"Tick(number={self.tick_number}, "
            f"transactions={self.total_transactions}, "
            f"events={self.events_triggered})"
        )
