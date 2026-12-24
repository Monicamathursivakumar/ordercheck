from datetime import datetime, timedelta

import pytest

from app import db
from app.models.core import PurchaseOrder
from app.services import approval_service
from tests.fixtures.orders import create_order


@pytest.mark.business_rules
def test_split_detection_finds_request_that_crosses_auto_limit(
    app_context, seeded, monkeypatch
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        status="Automatically Approved",
        total_paise=4_000_000,
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    detected, references = approval_service.detect_split(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        1_000_001,
        seeded["policy"],
    )
    assert detected is True
    assert len(references) == 1


@pytest.mark.business_rules
def test_split_detection_does_not_escalate_exact_auto_limit(
    app_context, seeded, monkeypatch
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        status="Automatically Approved",
        total_paise=4_000_000,
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    detected, _ = approval_service.detect_split(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        1_000_000,
        seeded["policy"],
    )
    assert detected is False


@pytest.mark.business_rules
def test_split_detection_includes_order_exactly_at_window_cutoff(
    app_context, seeded, monkeypatch
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        status="Automatically Approved",
        total_paise=4_000_000,
        created_at=now - timedelta(hours=24),
    )
    db.session.commit()

    detected, _ = approval_service.detect_split(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        1_000_001,
        seeded["policy"],
    )
    assert detected is True


@pytest.mark.business_rules
@pytest.mark.parametrize("status", ["Rejected", "Cancelled"])
def test_split_detection_ignores_rejected_and_cancelled_orders(
    app_context, seeded, monkeypatch, status
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        status=status,
        total_paise=4_000_000,
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    detected, references = approval_service.detect_split(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        1_000_001,
        seeded["policy"],
    )
    assert detected is False
    assert references == []


@pytest.mark.business_rules
def test_split_detection_does_not_mix_different_requesters(
    app_context, seeded, monkeypatch
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        requester="employee_peer",
        status="Automatically Approved",
        total_paise=4_000_000,
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    detected, _ = approval_service.detect_split(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        1_000_001,
        seeded["policy"],
    )
    assert detected is False


@pytest.mark.business_rules
def test_duplicate_detection_only_matches_same_user_department_and_product(
    app_context, seeded, monkeypatch
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    order = create_order(
        seeded,
        status="Approved",
        total_paise=100_000,
        items=[("standard", 1)],
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    duplicate, matches = approval_service.detect_duplicate(
        order.requester_id,
        order.department_id,
        [seeded["products"]["standard"].id],
        seeded["policy"],
    )
    assert duplicate is True
    assert matches[0].id == order.id


@pytest.mark.business_rules
@pytest.mark.parametrize("status", ["Rejected", "Cancelled"])
def test_duplicate_detection_ignores_rejected_and_cancelled_orders(
    app_context, seeded, monkeypatch, status
):
    now = datetime(2026, 1, 15, 12, 0, 0)
    monkeypatch.setattr(approval_service, "utcnow", lambda: now)
    create_order(
        seeded,
        status=status,
        total_paise=100_000,
        items=[("standard", 1)],
        created_at=now - timedelta(hours=1),
    )
    db.session.commit()

    duplicate, matches = approval_service.detect_duplicate(
        seeded["users"]["employee"].id,
        seeded["users"]["employee"].department_id,
        [seeded["products"]["standard"].id],
        seeded["policy"],
    )
    assert duplicate is False
    assert matches == []
