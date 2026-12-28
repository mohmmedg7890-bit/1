"""Service health checks."""
from __future__ import annotations


def check_health(checks: dict | None = None) -> dict:
    checks = checks or {}
    results = {}
    healthy = True
    for name, fn in checks.items():
        try:
            ok = bool(fn())
            detail = "ok" if ok else "reported unhealthy"
        except Exception as exc:  # health checks must report, never raise
            ok, detail = False, str(exc)
        results[name] = {"ok": ok, "detail": detail}
        healthy = healthy and ok
    return {"status": "ok" if healthy else "degraded", "checks": results}


def database_check(connection) -> bool:
    cursor = connection.cursor()
    cursor.execute("SELECT 1")
    return True


def health_payload(connection=None) -> dict:
    checks = {}
    if connection is not None:
        checks["database"] = lambda: database_check(connection)
    return check_health(checks)
