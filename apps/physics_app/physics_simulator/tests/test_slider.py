from __future__ import annotations

from app.schemas import PositionUpdate
from app.slider import PositionSlider


def test_set_position_invokes_subscribed_listener_once():
    slider = PositionSlider()
    received: list[PositionUpdate] = []
    slider.subscribe(received.append)

    slider.set_position(3.5)

    assert len(received) == 1
    assert received[0].new_x == 3.5


def test_value_reflects_most_recent_set_position():
    slider = PositionSlider()
    slider.set_position(1.0)
    slider.set_position(2.0)

    assert slider.value == 2.0


def test_two_subscribed_listeners_both_invoked():
    slider = PositionSlider()
    calls_a: list[PositionUpdate] = []
    calls_b: list[PositionUpdate] = []
    slider.subscribe(calls_a.append)
    slider.subscribe(calls_b.append)

    slider.set_position(7.0)

    assert len(calls_a) == 1
    assert len(calls_b) == 1
