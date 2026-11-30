## Definition

Acceleration measures how velocity changes over time. Following the same construction used in velocity.md, start with the average rate of change of v(t) over a small interval:

```
a_avg = (v(t + Δt) - v(t)) / Δt
```

Shrinking the interval to zero gives the instantaneous acceleration:

```
a(t) = lim_{Δt → 0} (v(t + Δt) - v(t)) / Δt = dv/dt
```

Because v(t) = dx/dt, substituting gives the second derivative of position:

```
a(t) = dv/dt = d/dt (dx/dt) = d²x/dt²
```

This is the key relationship: acceleration is not merely the first derivative of velocity in isolation — it is the *second* derivative of position. The chain is:

```
x(t)  →  v(t) = dx/dt  →  a(t) = dv/dt = d²x/dt²
```

## Worked Example

Continuing the x(t) = t**2 example from velocity.md, where v(t) = 2t was derived by taking the limit of the difference quotient.

Apply the same limit construction to v(t) = 2t:

```
(v(t + Δt) - v(t)) / Δt
= (2(t + Δt) - 2t) / Δt
= (2t + 2·Δt - 2t) / Δt
= 2·Δt / Δt
= 2
```

Taking the limit as Δt → 0:

```
a(t) = lim_{Δt → 0} 2 = 2
```

So a(t) = 2 m/s² — constant, independent of t. The same result follows directly from the second derivative of position:

```
x(t) = t**2
v(t) = dx/dt = 2t
a(t) = dv/dt = d²x/dt² = 2
```

At t = 3 s, the object has velocity v = 6 m/s (from velocity.md) and acceleration a = 2 m/s². The velocity is still increasing at that moment, at a steady rate of 2 m/s per second.

**Verification** — both differentiation steps match sympy:

```python
from sympy import symbols, diff
t = symbols('t')
x = t**2
v = diff(x, t)
a = diff(x, t, 2)
assert v == 2*t
assert a == 2
```

## Common Misconception

**Acceleration does not mean "speeding up."**

Acceleration is a change in *velocity*, and velocity is a vector quantity — it has both magnitude (speed) and direction. A change in either magnitude or direction constitutes acceleration, even if speed stays constant.

Consider an object moving in a circle at constant speed. At every instant its velocity vector is tangent to the circle. A quarter-turn later, that tangent points in a completely different direction. The speed has not changed, but the velocity has — so the object is accelerating. This acceleration points toward the center of the circle (centripetal acceleration) and has magnitude:

```
a = v**2 / r
```

where v is the constant speed and r is the radius. Even though the speedometer reads the same value throughout the motion, d²x/dt² is nonzero at every point on the path.

The error in thinking "acceleration = speeding up" comes from conflating the scalar speed with the vector velocity. It leads to the wrong conclusion that cruising through a curve at a steady 60 km/h involves no acceleration — it involves constant acceleration, directed inward, which is exactly what keeps the object on the circular path rather than flying off in a straight line.