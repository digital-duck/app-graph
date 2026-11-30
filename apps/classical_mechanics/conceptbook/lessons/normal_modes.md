# lessons/normal_modes.md

## Setup

Consider two identical masses, each of mass m, connected in a line by three springs each with spring constant k:

```
wall --[k]-- m1 --[k]-- m2 --[k]-- wall
```

Let x1(t) and x2(t) be the displacements of m1 and m2 from their respective equilibrium positions. Positive displacement is to the right.

When m1 is displaced by x1 and m2 by x2, the middle spring is stretched or compressed by (x2 - x1). The outer springs act independently on each mass.

## Equations of Motion

Applying F = m·a (from newtons_second_law.md) to each mass individually:

**Mass 1** experiences a restoring force from the left wall spring (−k·x1) and a force from the middle spring. The middle spring pulls m1 to the right if x2 > x1:

```
m·x1'' = -k·x1 + k·(x2 - x1)
m·x1'' = -k·x1 + k·x2 - k·x1
m·x1'' = -2k·x1 + k·x2
```

**Mass 2** experiences a restoring force from the right wall spring (−k·x2) and a force from the middle spring. The middle spring pulls m2 to the left if x1 < x2:

```
m·x2'' = -k·(x2 - x1) - k·x2
m·x2'' = -k·x2 + k·x1 - k·x2
m·x2'' = k·x1 - 2k·x2
```

In matrix form, with X = [x1, x2]^T:

```
m·X'' = K·X

where K = k · [[-2,  1],
               [ 1, -2]]
```

## Normal Mode Frequencies

For a normal mode the system oscillates at a single frequency ω, so we try X(t) = A·e^(iωt) with A a constant vector. Substituting into m·X'' = K·X:

```
m·(-ω²)·A·e^(iωt) = K·A·e^(iωt)
-mω²·A = K·A
K·A = -mω²·A
(K + mω²·I)·A = 0
```

This is an eigenvalue problem. For a non-trivial solution A ≠ 0 we need:

```
det(K + mω²·I) = 0
```

Let λ = mω² / k (dimensionless). Then K + mω²·I = k·[[-2+λ, 1], [1, -2+λ]].

```
det = k² · [(-2+λ)(-2+λ) - (1)(1)]
    = k² · [(λ-2)² - 1]
    = k² · [λ² - 4λ + 4 - 1]
    = k² · [λ² - 4λ + 3]
    = k² · (λ - 1)(λ - 3)
```

So det = 0 gives λ = 1 or λ = 3.

**Mode 1: λ = 1 → mω₁² = k**

```
ω₁ = sqrt(k/m)
```

Back-substituting into (K + mω₁²·I)·A = 0:

```
k·[[-1, 1], [1, -1]]·A = 0
```

Row 1: -A1 + A2 = 0 → A1 = A2. The two masses move in phase, with equal amplitude. This is the symmetric (in-phase) mode.

**Mode 2: λ = 3 → mω₂² = 3k**

```
ω₂ = sqrt(3k/m)
```

Back-substituting:

```
k·[[1, 1], [1, 1]]·A = 0
```

Row 1: A1 + A2 = 0 → A2 = -A1. The two masses move out of phase, equal and opposite. This is the antisymmetric mode.

**Summary:**

```
ω₁ = sqrt(k/m)       eigenvector [1,  1]  — symmetric mode
ω₂ = sqrt(3k/m)      eigenvector [1, -1]  — antisymmetric mode
```

**Verification** — characteristic polynomial roots and eigenvectors:

```python
from sympy import symbols, Matrix, sqrt, simplify

k, m = symbols('k m', positive=True)
K = k * Matrix([[-2, 1], [1, -2]])
M_inv = (1/m) * Matrix([[1, 0], [0, 1]])
A = M_inv * K

lam = symbols('lambda')
char_poly = (A - lam * Matrix([[1,0],[0,1]])).det()
assert simplify(char_poly - (lam**2 + (4*k/m)*lam + 3*k**2/m**2)) == 0

omega1_sq = k/m
omega2_sq = 3*k/m
v1 = (A + omega1_sq * Matrix([[1,0],[0,1]])) * Matrix([1, 1])
v2 = (A + omega2_sq * Matrix([[1,0],[0,1]])) * Matrix([1, -1])
assert simplify(v1) == Matrix([0, 0])
assert simplify(v2) == Matrix([0, 0])
```

The general solution is a superposition of the two modes:

```
x1(t) = C1·cos(ω₁t + φ1) + C2·cos(ω₂t + φ2)
x2(t) = C1·cos(ω₁t + φ1) - C2·cos(ω₂t + φ2)
```

where C1, C2, φ1, φ2 are set by initial conditions.

## Enrichment

The Lagrangian and Hamiltonian formulations recover the same equations of motion through a route that makes the eigenvalue structure more transparent.

The kinetic energy is:

```
T = (1/2)·m·x1'² + (1/2)·m·x2'²
```

The potential energy stored in the three springs is:

```
V = (1/2)·k·x1² + (1/2)·k·(x2-x1)² + (1/2)·k·x2²
  = (1/2)·k·(2x1² - 2x1x2 + 2x2²)
  = k·x1² - k·x1·x2 + k·x2²
```

The Lagrangian L = T - V, and the Euler-Lagrange equations d/dt(∂L/∂xi') - ∂L/∂xi = 0 reproduce exactly the equations of motion derived above via F = m·a.

The Hamiltonian H = T + V is the conserved total energy. In canonical variables (xi, pi = m·xi'), the Hamilton equations are:

```
xi' = ∂H/∂pi = pi/m
pi' = -∂H/∂xi
```

The second equation gives p1' = -∂H/∂x1 = -2k·x1 + k·x2, which is m·x1'' — the same result. The Lagrangian/Hamiltonian route is more systematic for large systems where writing forces by hand becomes error-prone, and it connects directly to the matrix K through the Hessian of V.