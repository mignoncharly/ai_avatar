import time
from collections import Counter

_started_at = time.time()
_request_counts: Counter[str] = Counter()
_status_counts: Counter[str] = Counter()
_event_counts: Counter[tuple[str, tuple[tuple[str, str], ...]]] = Counter()
_gauges: dict[tuple[str, tuple[tuple[str, str], ...]], float] = {}


def record_request(method: str, path: str, status_code: int) -> None:
    route_key = f"{method}:{path}"
    _request_counts[route_key] += 1
    _status_counts[str(status_code)] += 1


def increment_event(name: str, **labels: object) -> None:
    _event_counts[(name, _normalize_labels(labels))] += 1


def set_gauge(name: str, value: float, **labels: object) -> None:
    _gauges[(name, _normalize_labels(labels))] = value


def render_prometheus_metrics() -> str:
    lines = [
        "# HELP ai_avatar_pipeline_uptime_seconds Process uptime in seconds.",
        "# TYPE ai_avatar_pipeline_uptime_seconds gauge",
        f"ai_avatar_pipeline_uptime_seconds {int(time.time() - _started_at)}",
        "# HELP ai_avatar_pipeline_requests_total HTTP requests by method and path.",
        "# TYPE ai_avatar_pipeline_requests_total counter",
    ]
    for route_key, count in sorted(_request_counts.items()):
        method, _, path = route_key.partition(":")
        lines.append(f'ai_avatar_pipeline_requests_total{{method="{method}",path="{path}"}} {count}')
    lines.extend(
        [
            "# HELP ai_avatar_pipeline_responses_total HTTP responses by status code.",
            "# TYPE ai_avatar_pipeline_responses_total counter",
        ]
    )
    for status_code, count in sorted(_status_counts.items()):
        lines.append(f'ai_avatar_pipeline_responses_total{{status_code="{status_code}"}} {count}')
    lines.extend(
        [
            "# HELP ai_avatar_pipeline_events_total Operational events by type.",
            "# TYPE ai_avatar_pipeline_events_total counter",
        ]
    )
    for (name, labels), count in sorted(_event_counts.items()):
        lines.append(f'ai_avatar_pipeline_events_total{{event="{_escape_label(name)}"{_render_labels(labels)}}} {count}')
    lines.extend(
        [
            "# HELP ai_avatar_pipeline_readiness_check Current readiness check status, 1 for healthy and 0 for unhealthy.",
            "# TYPE ai_avatar_pipeline_readiness_check gauge",
        ]
    )
    for (name, labels), value in sorted(_gauges.items()):
        lines.append(f'ai_avatar_pipeline_{name}{{{_render_labels(labels).lstrip(",")}}} {value}')
    return "\n".join(lines) + "\n"


def reset_metrics() -> None:
    _request_counts.clear()
    _status_counts.clear()
    _event_counts.clear()
    _gauges.clear()


def _normalize_labels(labels: dict[str, object]) -> tuple[tuple[str, str], ...]:
    return tuple(sorted((str(key), _escape_label(str(value))) for key, value in labels.items()))


def _render_labels(labels: tuple[tuple[str, str], ...]) -> str:
    if not labels:
        return ""
    return "".join(f',{key}="{value}"' for key, value in labels)


def _escape_label(value: str) -> str:
    return value.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
