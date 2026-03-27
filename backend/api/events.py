"""
GET /events/today  — today's behavior event summary
GET /events/range  — events over a date range
"""
from collections import Counter
from datetime import date, timedelta

from fastapi import APIRouter, HTTPException, Query

from storage import sqlite_store

router = APIRouter()


def _build_summary(events: list[dict], date_label: str) -> dict:
    by_type: Counter = Counter()
    app_counter: Counter = Counter()

    for ev in events:
        event_type = ev.get("event_type") or "unknown"
        by_type[event_type] += 1
        app = ev.get("app_name") or ""
        if app:
            app_counter[app] += 1

    top_apps = [
        {"app_name": app, "count": count}
        for app, count in app_counter.most_common(5)
    ]

    return {
        "date": date_label,
        "total_events": len(events),
        "by_type": dict(by_type),
        "top_apps": top_apps,
        "events": events,
    }


@router.get("/events/today")
async def get_events_today():
    today_str = date.today().isoformat()
    events = await sqlite_store.get_events_today(today_str)
    return _build_summary(events, today_str)


@router.get("/events/range")
async def get_events_range(
    start: str = Query(..., description="Start date YYYY-MM-DD"),
    end: str = Query(..., description="End date YYYY-MM-DD"),
):
    # Basic validation
    try:
        date.fromisoformat(start)
        date.fromisoformat(end)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"Invalid date format: {exc}") from exc

    if start > end:
        raise HTTPException(status_code=400, detail="start must be <= end")

    events = await sqlite_store.get_events_range(start, end)
    label = f"{start}/{end}"
    return _build_summary(events, label)


@router.get("/events/stats")
async def get_events_stats(
    start: str = Query(default=None),
    end: str = Query(default=None),
):
    today = date.today()
    start_date = start or (today - timedelta(days=6)).isoformat()
    end_date = end or today.isoformat()
    try:
        date.fromisoformat(start_date)
        date.fromisoformat(end_date)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    events = await sqlite_store.get_events_range(start_date, end_date)
    summary = _build_summary(events, f"{start_date}/{end_date}")
    return {
        "start": start_date,
        "end": end_date,
        "by_type": summary["by_type"],
        "total_events": summary["total_events"],
        "top_apps": summary["top_apps"],
        "truncated": len(events) == 200,
    }
