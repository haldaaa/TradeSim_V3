"""
Internal metrics — simple in-memory counters.
Exposed on GET /metrics in Prometheus text format.
"""

from dataclasses import dataclass, field
from threading import Lock


@dataclass
class Metrics:
    _lock: Lock = field(default_factory=Lock, repr=False)

    ticks_total: int = 0
    b2b_transactions_total: int = 0
    b2c_transactions_total: int = 0
    events_triggered_total: int = 0
    bankruptcies_total: int = 0
    active_companies: int = 0
    active_suppliers: int = 0

    def record_tick(self, b2b: int, b2c: int, events: int) -> None:
        with self._lock:
            self.ticks_total += 1
            self.b2b_transactions_total += b2b
            self.b2c_transactions_total += b2c
            self.events_triggered_total += events

    def record_bankruptcy(self) -> None:
        with self._lock:
            self.bankruptcies_total += 1

    def set_active_entities(self, companies: int, suppliers: int) -> None:
        with self._lock:
            self.active_companies = companies
            self.active_suppliers = suppliers

    def reset(self) -> None:
        with self._lock:
            self.ticks_total = 0
            self.b2b_transactions_total = 0
            self.b2c_transactions_total = 0
            self.events_triggered_total = 0
            self.bankruptcies_total = 0
            self.active_companies = 0
            self.active_suppliers = 0

    def to_prometheus(self) -> str:
        lines = [
            "# HELP tradesim_ticks_total Total number of simulation ticks",
            "# TYPE tradesim_ticks_total counter",
            f"tradesim_ticks_total {self.ticks_total}",
            "",
            "# HELP tradesim_b2b_transactions_total Total B2B transactions",
            "# TYPE tradesim_b2b_transactions_total counter",
            f"tradesim_b2b_transactions_total {self.b2b_transactions_total}",
            "",
            "# HELP tradesim_b2c_transactions_total Total B2C transactions",
            "# TYPE tradesim_b2c_transactions_total counter",
            f"tradesim_b2c_transactions_total {self.b2c_transactions_total}",
            "",
            "# HELP tradesim_events_triggered_total Total events triggered",
            "# TYPE tradesim_events_triggered_total counter",
            f"tradesim_events_triggered_total {self.events_triggered_total}",
            "",
            "# HELP tradesim_bankruptcies_total Total company bankruptcies",
            "# TYPE tradesim_bankruptcies_total counter",
            f"tradesim_bankruptcies_total {self.bankruptcies_total}",
            "",
            "# HELP tradesim_active_companies Current active companies",
            "# TYPE tradesim_active_companies gauge",
            f"tradesim_active_companies {self.active_companies}",
            "",
            "# HELP tradesim_active_suppliers Current active suppliers",
            "# TYPE tradesim_active_suppliers gauge",
            f"tradesim_active_suppliers {self.active_suppliers}",
        ]
        return "\n".join(lines) + "\n"


# Global singleton
metrics = Metrics()
