# Classical Mechanics from First Principles

A ConceptBook tracing classical mechanics from four primitives — position, time, mass, and force — through five lessons that culminate in the normal-mode analysis of coupled oscillators. Position and time are first-radical primitives: every kinematic concept derives from them alone. Mass and force are second-radical primitives that enter when dynamics (causes of motion) are introduced.

## Contents

1. [velocity](lessons/velocity.md) — defines instantaneous velocity as the limit of average velocity, dx/dt, derived from position x(t) and time t
2. [acceleration](lessons/acceleration.md) — defines acceleration as dv/dt, building on velocity's x(t) = t^2 worked example to show the second derivative
3. [momentum](lessons/momentum.md) — introduces linear momentum p = m·v, combining the mass primitive with velocity
4. [newtons_second_law](lessons/newtons_second_law.md) — derives F = m·a from the force and mass primitives, enriched by momentum's formulation dp/dt
5. [normal_modes](lessons/normal_modes.md) — applies F = m·a to a coupled two-mass spring system, finds eigenfrequencies by requiring det(K + mω²I) = 0, and identifies the symmetric and antisymmetric modes as the capstone of the curriculum

## Prerequisite graph

```
position, time
    |
    v
velocity (dx/dt)
    |
    v
acceleration (dv/dt)

mass + velocity
    |
    v
momentum (m·v)

force + mass + acceleration ----enriched by---- momentum
    |
    v
newtons_second_law (F = m·a, equivalently dp/dt)
    |
    v
normal_modes  [capstone]
```

Position and time compose directly into velocity; velocity differentiates into acceleration. Mass joins the kinematic chain at momentum. Force enters at Newton's second law, which draws on mass and acceleration and is enriched by the momentum formulation. Normal modes is the capstone: it applies Newton's second law simultaneously to two coupled masses, then solves the resulting matrix eigenvalue problem.

## Applications

- **orbital_mechanics** — draws on newtons_second_law (gravity as the net force) and acceleration (centripetal acceleration in circular orbits, or the full second-derivative equations for elliptical ones)
- **robotics** — draws on velocity and acceleration (joint kinematics and trajectory planning), momentum (impulse-based collision response), and newtons_second_law (torque = I·α, the rotational analogue)