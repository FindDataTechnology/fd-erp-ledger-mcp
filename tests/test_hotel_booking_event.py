"""酒店预订作为三面共享单一订单事件（change: hotel-vertical-end-to-end 任务组 1）。

判据：`hotel.booking_recorded` 已注册、producer=erp、必填字段校验、stable_id 幂等、
不要求过账（requires_posting=false）。需要真实 Postgres（ERP_LEDGER_DATABASE_URL）；
未设置时本文件整体 skip（与本仓其余事件用例一致）。
"""
from __future__ import annotations

import pytest

from fd_erp_ledger_mcp import events
from fd_erp_ledger_mcp.db import connection

TENANT = "acme"
PAYLOAD = {
    "order_ref": "BK-1001", "hotel_id": "h1", "channel": "meituan",
    "amount": "300", "currency": "CNY", "room_nights": 2,
    "checkin": "2026-12-01", "checkout": "2026-12-03", "status": "settled",
    "at": "2026-12-01T00:00:00Z", "ancillary_revenue": "20", "guest_ref": "g-1",
}


def test_booking_event_registered_with_erp_producer(settings):
    with connection(settings) as conn:
        ev = events.append_event(
            conn, settings=settings, tenant_id=TENANT,
            event_type="hotel.booking_recorded", stable_id="booking:meituan:h1:BK-1001",
            occurred_at="2026-12-01T00:00:00Z", lane="ingest", payload=PAYLOAD)
    assert ev["event_type"] == "hotel.booking_recorded"
    assert ev["producer"] == "erp"
    assert ev["payload"]["order_ref"] == "BK-1001"


def test_booking_event_stable_id_is_idempotent(settings):
    sid = "booking:meituan:h1:BK-2002"
    with connection(settings) as conn:
        first = events.append_event(
            conn, settings=settings, tenant_id=TENANT,
            event_type="hotel.booking_recorded", stable_id=sid,
            occurred_at="2026-12-01T00:00:00Z", lane="ingest", payload=PAYLOAD)
        second = events.append_event(
            conn, settings=settings, tenant_id=TENANT,
            event_type="hotel.booking_recorded", stable_id=sid,
            occurred_at="2026-12-01T00:00:00Z", lane="ingest", payload=PAYLOAD)
    assert first["id"] == second["id"]
    assert second.get("duplicate") is True


def test_booking_event_rejects_missing_required_field(settings):
    bad = {k: v for k, v in PAYLOAD.items() if k != "room_nights"}
    with connection(settings) as conn:
        with pytest.raises(Exception) as ei:
            events.append_event(
                conn, settings=settings, tenant_id=TENANT,
                event_type="hotel.booking_recorded", stable_id="booking:meituan:h1:BAD",
                occurred_at="2026-12-01T00:00:00Z", lane="ingest", payload=bad)
    assert "room_nights" in str(ei.value)
