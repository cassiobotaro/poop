# Proposal

## Why

A POOP program cannot test itself as a Python program does: `import unittest`
is refused (ADR 9), and `assert_` stops at the first failure with no report.
The project owner chose to mirror `unittest`: a `TestCase` with the asserts,
tests as methods whose names begin with `test`, and a `main` that runs them.

## What Changes

- **`Unittest` is injected into every program**, beside the other injected
  classes, and has no instances.
- **`TestCase`** is an attribute a program subclasses, with `setUp`,
  `tearDown`, `fail`, `skipTest`, `maxDiff`, `longMessage` and the asserts
  ADR 279 lists, under `unittest`'s names.
- **`assertRaises` and `assertRaisesRegex` take a block** and answer the
  error it raised.
- **`main`** finds the program's test cases and runs them with CPython's
  runner, exiting with its status, or answering the result with `exit=False`.
- **`SkipTest`** is an attribute of `Unittest`.
- **`import unittest` is told where unittest is**. Every other import's
  sentence lists `Unittest`.
- **New ADR 279.**
- **Docs**: `README.md`, `MIGRATION.md`, `AGENTS.md`.

## Capabilities

### New Capabilities
- `unittest-type`: the injected `Unittest` class and what it answers.

### Modified Capabilities
- `no-import-validator`: the sentence lists `Unittest`, and `import unittest`
  names `Unittest`.

## Impact

- Code: `poop/types/unittest_.py`, `poop/transformers/unittest_.py`,
  `poop/transformers/_registry.py`, `poop/validators/no_import.py`.
- Tests: `tests/test_types/test_unittest.py`,
  `tests/test_validators/test_no_import.py`,
  `tests/test_transformers/test_namespace.py`,
  `tests/test_no_python_wording.py`.
- Docs: `README.md`, `MIGRATION.md`, `AGENTS.md`,
  `doc/adr/0279-unittest-runs-a-program-s-test-cases.md`.

## Out of scope

- **The decorators** `skip`, `skipIf`, `skipUnless` and `expectedFailure`,
  which POOP cannot apply.
- **`TestSuite`, `TestLoader`, `TextTestRunner`** and the rest of the runner's
  machinery, which `main` drives.
- **`IsolatedAsyncioTestCase`**, `setUpClass`, `tearDownClass`, `addCleanup`,
  `subTest`, `assertWarns` and `assertLogs`.
- **`main`'s `argv`**: the words after a program reach it through `Argparse`.
