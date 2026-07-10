from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

from app.observability.metrics import metrics

router = APIRouter(tags=["observability"])


@router.get("/metrics", response_class=PlainTextResponse)
def get_metrics():
    """Prometheus-compatible metrics endpoint."""
    return metrics.to_prometheus()
