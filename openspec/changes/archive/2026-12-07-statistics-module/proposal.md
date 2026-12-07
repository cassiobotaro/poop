# Proposal

## Why

A POOP program cannot take a mean, a median or a standard deviation without
writing it by hand, and `import statistics` is refused (ADR 9).
`examples/idiomatic/statistics.py` computes its "median" as the upper middle
element, which is not what `statistics.median` answers for an even count.

The project owner asked for Python's `statistics` module under the rules set
for `Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `list` has no `mean`, so the
functions live on `Statistics` alone.

## What Changes

- **`Statistics` is injected into every program**, beside `Try`, `With`,
  `Async`, `AsyncWith`, `Math` and `Random`, and has no instances: `Statistics()`
  answers `Statistics has no instances — send its functions to the class, as in
  Statistics.mean([1, 2, 3])`.
- **Every function of Python 3.15's `statistics` is a message of
  `Statistics`**, under its own name and with its own parameters: `mean`,
  `fmean`, `geometric_mean`, `harmonic_mean`, `median`, `median_low`,
  `median_high`, `median_grouped`, `mode`, `multimode`, `quantiles`, `pstdev`,
  `pvariance`, `stdev`, `variance`, `covariance`, `correlation`,
  `linear_regression`, `kde` and `kde_random`. Each answers what `statistics`
  answers, as a POOP value.
- **`linear_regression` answers a `LinearRegression`**, a `tuple` of slope and
  intercept that also answers `slope()` and `intercept()`.
- **`kde` and `kde_random` answer blocks**, called as Python's functions are.
- **`Statistics.NormalDist` is a POOP class**, with `from_samples`, the
  messages `mean`, `median`, `mode`, `stdev`, `variance`, `pdf`, `cdf`,
  `inv_cdf`, `zscore`, `overlap`, `quantiles`, `samples` and `negated`, and the
  operators `+`, `-`, `*`, `/` and `==`.
- **`Statistics.StatisticsError` is an exception mirror** under `ValueError`.
  A wrong value raises it with `statistics`'s own sentence; a wrong kind is
  refused as a `TypeError` in POOP's words.
- **`import statistics` is told where statistics is**: `import is forbidden —
  statistics is already in scope as Statistics, as in Statistics.mean([1, 2,
  3])`. Every other import's sentence lists `Statistics`.
- **The example `idiomatic/statistics.py`** renames its class to `Report`,
  which `Statistics` would otherwise shadow, and uses `Statistics`.
- **New ADR 96.**
- **Docs**: `README.md` (a *Statistics* section), `MIGRATION.md` (the import
  row, a `statistics` section and a `Statistics` reference), `AGENTS.md` (seven
  user-facing names).

## Capabilities

### New Capabilities
- `statistics-type`: the injected `Statistics` class, its functions,
  `LinearRegression` and `StatisticsError`.
- `normal-dist-type`: `Statistics.NormalDist`.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Statistics`, and
  `import statistics` names `Statistics`.

## Impact

- Code: `poop/types/statistics_.py`, `poop/types/normal_dist.py`,
  `poop/transformers/statistics_.py`, `poop/transformers/_registry.py`,
  `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_statistics.py`,
  `tests/test_types/test_normal_dist.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Examples: `examples/idiomatic/statistics.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0096-*.md`.
- Depends on the `math-messages` and `random-module` changes, whose injection
  mechanism it reuses.

## Out of scope

- **`Fraction` and `Decimal` data.** POOP has neither type.
- **Messages on the collections.** `xs.mean()` has no Python method behind it.
