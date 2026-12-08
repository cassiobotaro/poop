# Proposal

## Why

A POOP program that turns a colour from RGB into HSV, HLS or YIQ writes the
conversion by hand, and `import colorsys` is refused (ADR 9).

The project owner asked for Python's `colorsys` module under the rules set for
`Math` (ADR 94): the module is an injected class, its constants are
attributes, and a message lives on a POOP type only when Python has a builtin
or a method of that type behind it. Python's `float` and `tuple` have no
colour conversion, so the functions live on `Colorsys` alone.

## What Changes

- **`Colorsys` is injected into every program**, beside the other injected
  classes, and has no instances: `Colorsys()` answers `Colorsys has no
  instances — send its functions to the class, as in Colorsys.rgb_to_hsv(1.0,
  0.5, 0.0)`.
- **Every name in Python 3.15's `colorsys.__all__` is a message of
  `Colorsys`**, under its own name and with its own parameters:
  `rgb_to_yiq`, `yiq_to_rgb`, `rgb_to_hls`, `hls_to_rgb`, `rgb_to_hsv` and
  `hsv_to_rgb`. Each takes three real numbers and answers a `tuple` of three.
- **A wrong kind is refused in POOP's words** (`#rgb_to_hsv expects a real
  number, got a str`).
- **`import colorsys` is told where colorsys is**: `import is forbidden —
  colorsys is already in scope as Colorsys, as in Colorsys.rgb_to_hsv(1.0,
  0.5, 0.0)`. Every other import's sentence lists `Colorsys`.
- **New ADR 120.**
- **Docs**: `README.md` (a *Colorsys* section), `MIGRATION.md` (the import
  row, a `colorsys` section and a `Colorsys` reference), `AGENTS.md` (the
  injected names).

## Capabilities

### New Capabilities
- `colorsys-type`: the injected `Colorsys` class and its functions.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Colorsys`, and `import colorsys`
  names `Colorsys`.

## Impact

- Code: `poop/types/colorsys_.py`, `poop/transformers/colorsys_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_colorsys.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`, `doc/adr/0120-*.md`.

## Out of scope

- **`ONE_THIRD`, `ONE_SIXTH` and `TWO_THIRD`.** They are module globals the
  conversions use, outside `colorsys.__all__`; `Math` already answers the
  fractions a program needs.
- **Messages on `tuple` or `float`.** `(1, 0, 0).rgb_to_hsv()` has no Python
  method behind it.
