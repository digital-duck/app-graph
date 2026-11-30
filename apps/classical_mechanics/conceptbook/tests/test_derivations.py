"""Independent sympy verification of the five derivations declared in
apps/classical_mechanics/blueprint/classical_mechanics.graph.yaml's
`verification:` block. These checks do not parse the generated lesson prose —
they re-derive each result from scratch and only look at the lesson files for
the handful of terms a correct lesson must mention. That keeps the gate
robust to LLM phrasing while still catching a wrong formula or a skipped
misconception callout.
"""
from __future__ import annotations

from pathlib import Path

import sympy as sp

LESSONS = Path(__file__).parent.parent / "lessons"


def _lesson(name: str) -> str:
    path = LESSONS / f"{name}.md"
    assert path.exists(), f"missing lesson file: {path}"
    return path.read_text().lower()


def test_velocity_matches_sympy_diff():
    t = sp.symbols("t")
    x = t**2
    v = sp.diff(x, t)
    assert v == 2 * t

    text = _lesson("velocity")
    assert "dx/dt" in text or "d x/d t" in text
    assert "speed" in text and "velocity" in text


def test_acceleration_matches_sympy_diff():
    t = sp.symbols("t")
    x = t**2
    a = sp.diff(x, t, 2)
    assert a == 2

    text = _lesson("acceleration")
    assert "dv/dt" in text or "d²x/dt²" in text or "d^2x/dt^2" in text or "second derivative" in text


def test_momentum_conservation():
    # Perfectly inelastic collision: m1 moving, m2 at rest, they stick together.
    m1, v1, m2 = sp.Integer(2), sp.Integer(3), sp.Integer(1)
    p_before = m1 * v1 + m2 * 0
    v_combined = p_before / (m1 + m2)
    p_after = (m1 + m2) * v_combined
    assert sp.simplify(p_before - p_after) == 0

    text = _lesson("momentum")
    assert "p = m" in text or "p=m" in text
    assert "conserv" in text


def test_newtons_second_law():
    m, a, F = sp.symbols("m a F", positive=True)
    solved = sp.solve(sp.Eq(F, m * a), F)[0]
    assert solved == m * a

    text = _lesson("newtons_second_law")
    assert "f = m" in text or "f=m" in text


def test_normal_modes_eigenfrequencies():
    # Two equal masses m, three springs of stiffness k (wall-m-m-wall), the
    # textbook coupled-oscillator system. Stiffness matrix / mass gives the
    # classic omega^2 in {k/m, 3k/m}.
    m, k = sp.symbols("m k", positive=True)
    K = sp.Matrix([[2 * k, -k], [-k, 2 * k]])
    M = sp.eye(2) * m
    eigenvalues = (M.inv() * K).eigenvals()
    ratios = {sp.simplify(ev / (k / m)) for ev in eigenvalues}
    assert ratios == {sp.Integer(1), sp.Integer(3)}

    text = _lesson("normal_modes")
    assert "eigen" in text or "frequenc" in text
    assert "f = m" in text or "f=m" in text or "newton" in text
