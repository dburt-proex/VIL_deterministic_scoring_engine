from app.core.models import Route
from app.core.routing import route_signal


def test_pass_route():
    assert route_signal(8.0, []) == Route.PASS


def test_review_route():
    assert route_signal(5.5, []) == Route.REVIEW


def test_clarify_route():
    assert route_signal(3.2, []) == Route.CLARIFY


def test_archive_route():
    assert route_signal(1.2, []) == Route.ARCHIVE


def test_halt_overrides_score():
    assert route_signal(9.5, ["policy_violation"]) == Route.HALT


def test_all_routing_boundaries_are_inclusive_at_thresholds():
    assert route_signal(8.0) == Route.PASS
    assert route_signal(7.99) == Route.REVIEW
    assert route_signal(5.0) == Route.REVIEW
    assert route_signal(4.99) == Route.CLARIFY
    assert route_signal(3.0) == Route.CLARIFY
    assert route_signal(2.99) == Route.ARCHIVE
    assert route_signal(0.0) == Route.ARCHIVE


def test_every_default_halt_flag_overrides_high_score():
    from app.core.routing import DEFAULT_HALT_FLAGS

    for flag in DEFAULT_HALT_FLAGS:
        assert route_signal(10.0, [flag]) == Route.HALT
