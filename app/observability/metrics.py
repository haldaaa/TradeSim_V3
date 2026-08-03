"""
Internal metrics — simple in-memory counters and gauges.
Exposed on GET /metrics in Prometheus text format.

Two kinds of metrics:
  - Activity counters, incremented as events happen (transactions, spawns, blocks...)
  - Business snapshot gauges, set once per tick at the end of the cycle
    (engine step 9) so Prometheus always scrapes a COHERENT picture —
    never a half-updated mid-tick state.

Labeled metrics (e.g. events by type) are plain dicts {label_value: count}.
Label values must come from a small, fixed set (event types, categories,
product names) — never unbounded values like run_id.
"""

from dataclasses import dataclass, field
from threading import Lock


def _escape(value: str) -> str:
    """Escape a label value per the Prometheus exposition format."""
    return value.replace("\\", "\\\\").replace('"', '\\"')


@dataclass
class Metrics:
    _lock: Lock = field(default_factory=Lock, repr=False)

    # --- Activity counters (V1) ---
    ticks_total: int = 0
    b2b_transactions_total: int = 0
    b2c_transactions_total: int = 0
    events_triggered_total: int = 0
    bankruptcies_total: int = 0
    active_companies: int = 0
    active_suppliers: int = 0

    # --- Business counters (money & volume) ---
    b2c_revenue_eur_total: float = 0.0
    b2b_spending_eur_total: float = 0.0
    b2c_units_total: int = 0
    b2b_units_total: int = 0
    companies_spawned_total: int = 0
    suppliers_spawned_total: int = 0

    # --- Metrics owned by optional rules ---
    # A rule declares its own metrics; they exist only while the rule does.
    # {metric_name: value} plus the help text collected alongside.
    rule_counters: dict = field(default_factory=dict)
    rule_gauges: dict = field(default_factory=dict)
    rule_metric_help: dict = field(default_factory=dict)

    # --- Labeled counters ---
    events_triggered_by_type: dict = field(default_factory=dict)   # {event_type: count}
    purchases_blocked_by_reason: dict = field(default_factory=dict)  # {reason: count}

    # --- Optional rules on/off state: {rule_id: (category, 0 or 1)} ---
    rules_state: dict = field(default_factory=dict)

    # --- Business snapshot gauges (set once per tick) ---
    company_budget_eur: float = 0.0
    company_budget_avg_eur: float = 0.0
    tax_rate_avg: float = 1.0
    tax_rate_max: float = 1.0
    companies_taxed_above_standard: int = 0
    company_inventory_units: int = 0
    products_out_of_stock: int = 0
    products_under_inflation: int = 0
    products_blocked: int = 0
    price_index: float = 100.0
    tick_duration_ms: float = 0.0
    supplier_stock_by_category: dict = field(default_factory=dict)  # {category: units}
    product_price_by_name: dict = field(default_factory=dict)       # {product: price}
    events_active_by_type: dict = field(default_factory=dict)       # {event_type: count}

    # ------------------------------------------------------------------
    # Activity recording
    # ------------------------------------------------------------------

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

    # ------------------------------------------------------------------
    # Business recording (called from actions/effects as things happen)
    # ------------------------------------------------------------------

    def record_b2b_purchase(self, cost: float, units: int) -> None:
        with self._lock:
            self.b2b_spending_eur_total += cost
            self.b2b_units_total += units

    def record_b2c_sale(self, revenue: float, units: int) -> None:
        with self._lock:
            self.b2c_revenue_eur_total += revenue
            self.b2c_units_total += units

    def record_event_triggered(self, event_type: str) -> None:
        with self._lock:
            self.events_triggered_by_type[event_type] = (
                self.events_triggered_by_type.get(event_type, 0) + 1
            )

    def record_purchase_blocked(self, reason: str) -> None:
        with self._lock:
            self.purchases_blocked_by_reason[reason] = (
                self.purchases_blocked_by_reason.get(reason, 0) + 1
            )

    def increment_rule_counter(self, name: str, value: float, help_text: str) -> None:
        """A counter owned by an optional rule — accumulates, never decreases."""
        with self._lock:
            self.rule_counters[name] = self.rule_counters.get(name, 0.0) + value
            self.rule_metric_help[name] = help_text

    def set_rule_gauge(self, name: str, value: float, help_text: str) -> None:
        """A gauge owned by an optional rule — reflects the present."""
        with self._lock:
            self.rule_gauges[name] = value
            self.rule_metric_help[name] = help_text

    def set_rules_state(self, state: dict) -> None:
        """{rule_id: (category, 0|1)} — which optional rules are currently active."""
        with self._lock:
            self.rules_state = dict(state)

    def record_company_spawned(self) -> None:
        with self._lock:
            self.companies_spawned_total += 1

    def record_supplier_spawned(self) -> None:
        with self._lock:
            self.suppliers_spawned_total += 1

    # ------------------------------------------------------------------
    # Business snapshot (called once per tick, engine step 9)
    # ------------------------------------------------------------------

    def set_business_snapshot(
        self,
        *,
        budget_total: float,
        budget_avg: float,
        tax_rate_avg: float,
        tax_rate_max: float,
        companies_taxed_above_standard: int,
        inventory_units: int,
        out_of_stock: int,
        under_inflation: int,
        blocked_products: int,
        price_index: float,
        tick_duration_ms: float,
        stock_by_category: dict,
        price_by_product: dict,
        active_events_by_type: dict,
    ) -> None:
        with self._lock:
            self.company_budget_eur = round(budget_total, 2)
            self.company_budget_avg_eur = round(budget_avg, 2)
            self.tax_rate_avg = round(tax_rate_avg, 4)
            self.tax_rate_max = round(tax_rate_max, 4)
            self.companies_taxed_above_standard = companies_taxed_above_standard
            self.company_inventory_units = inventory_units
            self.products_out_of_stock = out_of_stock
            self.products_under_inflation = under_inflation
            self.products_blocked = blocked_products
            self.price_index = round(price_index, 2)
            self.tick_duration_ms = tick_duration_ms
            self.supplier_stock_by_category = dict(stock_by_category)
            self.product_price_by_name = dict(price_by_product)
            self.events_active_by_type = dict(active_events_by_type)

    # ------------------------------------------------------------------

    def reset(self) -> None:
        """Reset everything — called on simulation Stop (metrics are per-run)."""
        with self._lock:
            self.ticks_total = 0
            self.b2b_transactions_total = 0
            self.b2c_transactions_total = 0
            self.events_triggered_total = 0
            self.bankruptcies_total = 0
            self.active_companies = 0
            self.active_suppliers = 0
            self.b2c_revenue_eur_total = 0.0
            self.b2b_spending_eur_total = 0.0
            self.b2c_units_total = 0
            self.b2b_units_total = 0
            self.companies_spawned_total = 0
            self.suppliers_spawned_total = 0
            self.rule_counters = {}
            self.rule_gauges = {}
            # rule_metric_help is kept: it describes the rules, not the run
            self.events_triggered_by_type = {}
            self.purchases_blocked_by_reason = {}
            # rules_state is NOT reset: it describes the configuration,
            # not the run. It is refreshed on every tick anyway.
            self.company_budget_eur = 0.0
            self.company_budget_avg_eur = 0.0
            self.tax_rate_avg = 1.0
            self.tax_rate_max = 1.0
            self.companies_taxed_above_standard = 0
            self.company_inventory_units = 0
            self.products_out_of_stock = 0
            self.products_under_inflation = 0
            self.products_blocked = 0
            self.price_index = 100.0
            self.tick_duration_ms = 0.0
            self.supplier_stock_by_category = {}
            self.product_price_by_name = {}
            self.events_active_by_type = {}

    # ------------------------------------------------------------------
    # Prometheus exposition
    # ------------------------------------------------------------------

    def to_prometheus(self) -> str:
        lines: list[str] = []

        def metric(name: str, mtype: str, help_text: str, value) -> None:
            lines.append(f"# HELP tradesim_{name} {help_text}")
            lines.append(f"# TYPE tradesim_{name} {mtype}")
            lines.append(f"tradesim_{name} {value}")
            lines.append("")

        def labeled(name: str, mtype: str, help_text: str, label: str, values: dict) -> None:
            lines.append(f"# HELP tradesim_{name} {help_text}")
            lines.append(f"# TYPE tradesim_{name} {mtype}")
            for key in sorted(values):
                lines.append(f'tradesim_{name}{{{label}="{_escape(str(key))}"}} {values[key]}')
            lines.append("")

        # --- Activity ---
        metric("ticks_total", "counter", "Total number of simulation ticks", self.ticks_total)
        metric("b2b_transactions_total", "counter", "Total B2B transactions", self.b2b_transactions_total)
        metric("b2c_transactions_total", "counter", "Total B2C transactions", self.b2c_transactions_total)
        metric("events_triggered_total", "counter", "Total events triggered", self.events_triggered_total)
        metric("bankruptcies_total", "counter", "Total company bankruptcies", self.bankruptcies_total)
        metric("active_companies", "gauge", "Current active companies", self.active_companies)
        metric("active_suppliers", "gauge", "Current active suppliers", self.active_suppliers)

        # --- Money & volume ---
        metric("b2c_revenue_eur_total", "counter", "Cumulated revenue from customer sales (EUR)", round(self.b2c_revenue_eur_total, 2))
        metric("b2b_spending_eur_total", "counter", "Cumulated company spending on suppliers (EUR)", round(self.b2b_spending_eur_total, 2))
        metric("b2c_units_total", "counter", "Total units sold to the customer market", self.b2c_units_total)
        metric("b2b_units_total", "counter", "Total units bought from suppliers", self.b2b_units_total)
        metric("companies_spawned_total", "counter", "Companies created dynamically", self.companies_spawned_total)
        metric("suppliers_spawned_total", "counter", "Suppliers created dynamically", self.suppliers_spawned_total)

        # --- Metrics declared by the optional rules currently loaded ---
        for name in sorted(self.rule_counters):
            metric(name, "counter",
                   self.rule_metric_help.get(name, name),
                   round(self.rule_counters[name], 2))
        for name in sorted(self.rule_gauges):
            metric(name, "gauge",
                   self.rule_metric_help.get(name, name),
                   round(self.rule_gauges[name], 2))

        # --- Labeled counters ---
        labeled("events_triggered_by_type_total", "counter",
                "Events triggered, by event type", "type", self.events_triggered_by_type)
        labeled("purchases_blocked_total", "counter",
                "Purchase attempts rejected, by reason", "reason", self.purchases_blocked_by_reason)

        # --- Business snapshot gauges ---
        metric("company_budget_eur", "gauge", "Total budget of active companies (EUR)", self.company_budget_eur)
        metric("company_budget_avg_eur", "gauge", "Average budget of active companies (EUR)", self.company_budget_avg_eur)
        metric("tax_rate_avg", "gauge", "Average company tax rate (1.0 = standard)", self.tax_rate_avg)
        metric("tax_rate_max", "gauge", "Highest company tax rate currently applied", self.tax_rate_max)
        metric("companies_taxed_above_standard", "gauge",
               "Companies paying more than the standard operating cost",
               self.companies_taxed_above_standard)
        metric("company_inventory_units", "gauge", "Total units held in company inventories", self.company_inventory_units)
        metric("products_out_of_stock", "gauge", "Products with zero stock across all suppliers", self.products_out_of_stock)
        metric("products_under_inflation", "gauge", "Products whose effective price is above base price", self.products_under_inflation)
        metric("products_blocked", "gauge", "Products currently blocked by embargo/unavailability", self.products_blocked)
        metric("price_index", "gauge", "Market price index (100 = base prices)", self.price_index)
        metric("tick_duration_ms", "gauge", "Duration of the last tick in milliseconds", self.tick_duration_ms)
        labeled("supplier_stock_units", "gauge",
                "Total supplier stock, by product category", "category", self.supplier_stock_by_category)
        labeled("product_price_eur", "gauge",
                "Current effective price per product (EUR)", "product", self.product_price_by_name)
        labeled("events_active", "gauge",
                "Currently active events, by type", "type", self.events_active_by_type)

        # --- Optional rules state (two labels: rule + category) ---
        # Lets Grafana show WHEN a rule was switched on, and gives a machine
        # learning model the regime under which each data point was produced.
        # Nothing is emitted when no rule is loaded — an empty metric family
        # would be a leftover of rules that no longer exist.
        if self.rules_state:
            lines.append(
                "# HELP tradesim_rule_enabled Optional rule currently active (1) or not (0)"
            )
            lines.append("# TYPE tradesim_rule_enabled gauge")
            for rule_id in sorted(self.rules_state):
                category, value = self.rules_state[rule_id]
                lines.append(
                    f'tradesim_rule_enabled{{rule="{_escape(rule_id)}",'
                    f'category="{_escape(category)}"}} {value}'
                )
            lines.append("")

        return "\n".join(lines)


# Global singleton
metrics = Metrics()
