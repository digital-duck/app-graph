## Definition

Newton's second law states that the net force acting on an object equals the product of its mass and its acceleration:

```
F = m·a
```

Each quantity has units that make this consistent: force in newtons (N), mass in kilograms (kg), acceleration in m/s². One newton is defined as exactly the force required to accelerate a 1 kg mass at 1 m/s²:

```
1 N = 1 kg · m/s²
```

The law is a vector relationship — F and a point in the same direction. Mass m is a positive scalar, so the acceleration is always in the direction of the net force.

## Worked Example

A 4 kg block is pushed horizontally across a frictionless surface and accelerates at 3 m/s². What net force is acting on it?

Given: m = 4 kg, a = 3 m/s², find F.

```
F = m·a = 4 kg · 3 m/s² = 12 N
```

Now suppose instead the net force is known to be 12 N but the mass is unknown, and a is still 3 m/s²:

```
m = F / a = 12 N / 3 m/s² = 4 kg
```

Finally, if m = 4 kg and F = 12 N, and acceleration is the unknown:

```
a = F / m = 12 N / 4 kg = 3 m/s²
```

All three rearrangements follow from the same equation. The law constrains the trio (F, m, a): specify any two and the third is determined.

**Verification** — arithmetic check for all three forms:

```python
F, m, a = 12, 4, 3
assert F == m * a
assert m == F / a
assert a == F / m
```

## Enrichment

*This section draws on momentum.md. The definition above stands on its own — what follows is a deeper view of why F = m·a has the form it does.*

Momentum p is defined as the product of mass and velocity:

```
p = m·v
```

Taking the time derivative of p:

```
dp/dt = d(m·v)/dt
```

For an object whose mass does not change over time, m is a constant with respect to t and can be pulled outside the derivative:

```
dp/dt = m · dv/dt        [constant-mass assumption used here]
```

From acceleration.md, dv/dt is exactly the acceleration a(t). Substituting:

```
dp/dt = m · a
```

Comparing with Newton's second law:

```
F = m·a = dp/dt
```

So F = dp/dt is not a separate law — it is Newton's second law expressed in terms of momentum rather than acceleration. The two forms are equivalent whenever mass is constant.

The momentum form is more general: it remains correct even when mass changes over time (such as a rocket burning fuel), because the product rule gives:

```
dp/dt = d(m·v)/dt = m·dv/dt + v·dm/dt
```

The extra term v·dm/dt matters when mass is not constant. F = m·a silently discards that term — which is fine for most everyday problems where the object's mass is fixed, but not for variable-mass systems.