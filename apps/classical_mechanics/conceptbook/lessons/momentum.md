## Definition

Momentum is the product of an object's mass and its velocity:

```
p = m·v
```

where m is mass (kg) and v is velocity (m/s), so p has units of kg·m/s.

Continuing the x(t) = t**2 example from velocity.md: at t = 3 s, v = 6 m/s. If the object has mass m = 2 kg, its momentum at that instant is:

```
p = 2 kg · 6 m/s = 12 kg·m/s
```

Because v is a signed quantity, so is p. A 2 kg object moving at -6 m/s carries momentum -12 kg·m/s — same magnitude, opposite direction.

## Conservation

**Precondition:** the following holds only for an *isolated system* — one in which the net external force on the system is zero. It does not hold when external forces act (friction from the ground, an applied push, gravity from outside the system, etc.).

For an isolated system of any number of objects, the total momentum:

```
p_total = m1·v1 + m2·v2 + ...
```

is constant in time. This follows directly from Newton's second law: if the net external force is zero, dp_total/dt = 0, so p_total cannot change.

Internal forces — the forces the objects exert on each other — come in Newton's-third-law pairs that cancel in the sum, so they never alter the total.

## Worked Example: Perfectly Inelastic Collision

Two carts on a frictionless track (net external force = 0, so momentum is conserved).

```
m1 = 3 kg,  v1 = 4 m/s   (moving right)
m2 = 1 kg,  v2 = 0 m/s   (at rest)
```

Total momentum before:

```
p_before = m1·v1 + m2·v2
         = 3·4 + 1·0
         = 12 + 0
         = 12 kg·m/s
```

The carts collide and stick together (perfectly inelastic). Combined mass:

```
m_total = m1 + m2 = 3 + 1 = 4 kg
```

Conservation requires p_after = p_before = 12 kg·m/s:

```
v_after = p_after / m_total = 12 / 4 = 3 m/s
```

**Check** — verify numerically that momentum is conserved:

```python
m1, v1_before = 3, 4
m2, v2_before = 1, 0
p_before = m1 * v1_before + m2 * v2_before   # 12

m_total = m1 + m2                             # 4
v_after = p_before / m_total                  # 3.0
p_after = m_total * v_after                   # 12.0

assert p_before == p_after
```

The system's total momentum is 12 kg·m/s before and after — conserved, as required. Kinetic energy is *not* conserved in a perfectly inelastic collision (it drops from 24 J to 18 J), which is fine: energy conservation is a separate law and applies here only when no energy is lost to deformation or heat.