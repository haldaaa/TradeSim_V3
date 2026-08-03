from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from app.domain.optional_rules import RULE_REGISTRY, is_rule_enabled
from app.observability.metrics import metrics

router = APIRouter(tags=["observability"])


@router.get("/metrics", response_class=PlainTextResponse)
def get_metrics():
    """
    Prometheus-compatible metrics endpoint.

    The state of the optional rules is refreshed here rather than during a tick:
    it describes the CONFIGURATION, not the simulation, so it must be published
    even when nothing is running. Reading it costs nothing (in-memory settings,
    no database access), so there is no coherence issue — unlike the business
    gauges, which are deliberately computed between two ticks.
    """
    metrics.set_rules_state({
        rule.id: (rule.category, 1 if is_rule_enabled(rule.id) else 0)
        for rule in RULE_REGISTRY.values()
    })
    return metrics.to_prometheus()
