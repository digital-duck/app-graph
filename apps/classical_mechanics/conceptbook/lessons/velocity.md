## Definition

Velocity measures how position changes over time. To make that precise, start with the *average velocity* over a small interval: if an object moves from position x(t) to position x(t + Δt), the average rate of change is

```
v_avg = (x(t + Δt) - x(t)) / Δt
```

This ratio tells you how fast position changed *on average* across the interval Δt. To get the velocity at a single instant, shrink the interval toward zero:

```
v(t) = lim_{Δt → 0} (x(t + Δt) - x(t)) / Δt
```

This limit is the derivative of x with respect to t:

```
v(t) = dx/dt
```

The limit exists whenever x(t) is differentiable at t. When it does, v(t) gives both the *rate* of change (how fast) and the *sign* of that change (which direction along the axis).

## Worked Example

Let x(t) = t**2 (position in meters, t in seconds).

Apply the difference quotient:

```
(x(t + Δt) - x(t)) / Δt
= ((t + Δt)**2 - t**2) / Δt
= (t**2 + 2t·Δt + Δt**2 - t**2) / Δt
= (2t·Δt + Δt**2) / Δt
= 2t + Δt
```

Taking the limit as Δt → 0:

```
v(t) = lim_{Δt → 0} (2t + Δt) = 2t
```

So v(t) = 2t. At t = 3 s, v = 6 m/s; at t = 0, the object is momentarily at rest.

**Verification** — this matches symbolic differentiation:

```python
from sympy import symbols, diff
t = symbols('t')
assert diff(t**2, t) == 2*t
```

## Common Misconception

**Velocity and speed are not the same thing.**

Velocity is a *signed* (or, in higher dimensions, directional) quantity. v(t) = 2t is negative for t < 0, meaning the object moves in the negative-x direction during that interval.

Speed is the *magnitude* of velocity:

```
speed(t) = |v(t)| = |2t|
```

Speed is always non-negative and carries no directional information. An object moving left at 5 m/s and one moving right at 5 m/s have the same speed but opposite velocities.

A common error is writing "the velocity was 60 km/h" when the intended meaning is 60 km/h *northward*. Dropping the direction collapses velocity into speed and loses information that matters whenever you need to add or subtract motion (for example, when combining the velocity of a boat relative to water with the velocity of the current).