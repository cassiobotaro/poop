## REMOVED Requirements

### Requirement: A Float answers whether it is NaN, infinite or finite
**Reason**: Python's `float` has no `isnan`, `isinf` or `isfinite` method;
they are `math` functions, and a number answers only what Python's own number
answers (ADR 94).
**Migration**: `x.isnan()` is `Math.isnan(x)`; likewise `isinf` and
`isfinite`.

### Requirement: A Float answers whether it is normal or subnormal
**Reason**: `isnormal` and `issubnormal` are `math` functions, not `float`
methods (ADR 94).
**Migration**: `x.isnormal()` is `Math.isnormal(x)`; likewise `issubnormal`.

### Requirement: A Float answers its sign bit
**Reason**: `signbit` is a `math` function, not a `float` method (ADR 94).
**Migration**: `x.signbit()` is `Math.signbit(x)`.
