from __future__ import annotations

from datetime import datetime, timezone

from app.calculator import VelocityCalculator
from app.schemas import PositionUpdate
from app.velocity_graph import VelocityGraph


def test_redraw_curve_appends_one_history_entry():
    graph = VelocityGraph(VelocityCalculator())
    event = PositionUpdate(new_x=5.0, timestamp=datetime.now(timezone.utc))

    graph.redraw_curve(event)

    assert len(graph.history) == 1


def test_redraw_curve_velocity_matches_calculator():
    calc = VelocityCalculator()
    graph = VelocityGraph(calc, dt=1.0)
    t1 = datetime.now(timezone.utc)
    t2 = datetime.now(timezone.utc)

    graph.redraw_curve(PositionUpdate(new_x=4.0, timestamp=t1))
    graph.redraw_curve(PositionUpdate(new_x=10.0, timestamp=t2))

    assert graph.history[1][1] == 6.0
